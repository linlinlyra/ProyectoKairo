"""Medidas descriptivas de frenado/inversión, sin reajustar políticas."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def angular_speed(t, yaw, half_window=.15):
    output = []
    for time in t:
        mask = np.abs(t-time) <= half_window
        if np.count_nonzero(mask) < 3:
            mask = np.abs(t-time) <= .25
        if np.count_nonzero(mask) < 3:
            output.append(float('nan'))
            continue
        output.append(float(np.polyfit(t[mask]-time, yaw[mask], 1)[0]))
    return np.array(output)


def sustained_time(t, values, switch, condition, duration=.2):
    for i in range(len(t)):
        if t[i] < switch or t[-1]-t[i] < duration:
            continue
        end = int(np.searchsorted(t, t[i]+duration))
        if end >= len(t):
            continue
        window = values[i:end+1]
        if len(window) >= 3 and np.all(condition(window)):
            return float(t[i]-switch)
    return None


def main():
    root = Path(sys.argv[1])
    protocol = json.loads((root/'protocolo.json').read_text())
    summary = json.loads((root/'resumen.json').read_text())
    if len(summary) != len(protocol['ensayos']):
        raise ValueError('Lote incompleto')
    count = len(protocol['ensayos'])
    fig, axes = plt.subplots(2, 4, figsize=(17, 9), constrained_layout=True) if count == 8 else plt.subplots(1, count, figsize=(7*count, 5), constrained_layout=True)
    axes = np.atleast_1d(axes)
    results = []
    for case, ax in zip(protocol['ensayos'], axes.flat):
        folder = root/case['nombre']
        if (folder/'registro_incompleto.json').exists():
            raise ValueError('Registro marcado como incompleto')
        with (folder/'muestras.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        commands = json.loads((folder/'ordenes.json').read_text())
        if len(commands) != 2:
            raise ValueError('Se esperan exactamente dos órdenes por ensayo')
        t = np.array([float(r['tiempo_s']) for r in rows])
        yaw = np.unwrap(np.array([float(r['real_yaw']) for r in rows]))
        total = sum(s['duracion_s'] for s in case['segmentos'])
        if len(t) < 30 or np.any(np.diff(t) <= 0) or t[-1] < total-.15:
            raise ValueError('Cobertura temporal insuficiente')
        switch = commands[1]['tiempo_s']
        omega = angular_speed(t, yaw)
        before = (t >= switch-.35) & (t <= switch-.05)
        if np.count_nonzero(before) < 3:
            before = (t >= switch-.5) & (t <= switch-.02)
        if np.count_nonzero(before) < 3:
            raise ValueError('No se puede medir velocidad previa con tres muestras')
        initial_speed = float(np.polyfit(t[before], yaw[before], 1)[0])
        if case['modo'] == 'frenado':
            latency = sustained_time(t, omega, switch, lambda x: np.abs(x) <= .1)
        else:
            target_sign = np.sign(commands[1]['w'])
            latency = sustained_time(t, omega, switch, lambda x: x*target_sign >= .1)
        final_indices = np.flatnonzero(np.isfinite(omega) & (t >= t[-1]-.25))
        final_index = int(final_indices[-1]) if len(final_indices) else None
        result = {'ensayo': case['nombre'], 'modo': case['modo'], 'sentido_inicial': case['sentido'],
            'permanencia_s': case['permanencia_s'], 'cambio_real_orden_s': switch,
            'w_previa_real_rad_s': initial_speed,
            'intervalo_estimacion_previa_s': [float(t[before][0]-switch), float(t[before][-1]-switch)],
            'latencia_umbral_s': latency, 'umbral_no_observado': latency is None,
            'observacion_post_cambio_s': float(t[-1]-switch),
            'giro_post_cambio_rad': float(yaw[-1]-np.interp(switch, t, yaw)),
            'w_final_estimada_rad_s': float(omega[final_index]) if final_index is not None else None,
            'tiempo_estimacion_final_s': float(t[final_index]) if final_index is not None else None,
            'muestras_velocidad_validas': int(np.count_nonzero(np.isfinite(omega))), 'muestras': len(t),
            'max_intervalo_muestras_s': float(np.max(np.diff(t)))}
        results.append(result)
        ax.plot(t-switch, omega, label='ω real estimada')
        order = np.where(t < switch, commands[0]['w'], commands[1]['w'])
        ax.plot(t-switch, order, '--', label='ω ordenada')
        ax.axvline(0., color='gray', alpha=.5)
        ax.axhline(0., color='gray', alpha=.3)
        ax.set(title=case['nombre'], xlabel='Tiempo desde cambio (s)', ylabel='Velocidad angular (rad/s)')
        ax.grid(alpha=.2)
        ax.legend(fontsize=7)
    fig.savefig(root/'frenado_inversion.png', dpi=140)
    plt.close(fig)
    result = {'modelo_sha256': hashlib.sha256((root/'modelo_evaluado.sdf').read_bytes()).hexdigest(),
        'metodo': 'Pendiente local de yaw continuo: ventana +/-0.15 s, ampliable a +/-0.25 s si hay menos de 3 muestras.',
        'criterio_frenado': '|w real| <=0.1 rad/s durante al menos 0.2 s',
        'criterio_inversion': 'w real en nuevo sentido con magnitud >=0.1 rad/s durante al menos 0.2 s',
        'ensayos': results, 'limite': 'Una ejecución por condición; estimación suavizada, no latencia exacta del actuador.'}
    (root/'analisis.json').write_text(json.dumps(result, indent=2)+'\n')
    lines = ['# Frenado e inversión angular', '',
        f'{count} ensayos con reset independiente y velocidad lineal constante de',
        '0,05 m/s. Las permanencias y ventanas posteriores se conservan en',
        '`protocolo.json`. No hay parada entre segmentos.',
        'w=0 con v=0,05 es una orden diagnóstica; no modifica las cinco acciones DQN.', '',
        '| Ensayo | ω real antes (rad/s) | Tiempo hasta umbral (s) | ω final estimada (rad/s) |',
        '|---|---:|---:|---:|']
    for r in results:
        latency = f"{r['latencia_umbral_s']:.3f}" if r['latencia_umbral_s'] is not None else 'No observado'
        final_speed = f"{r['w_final_estimada_rad_s']:.3f}" if r['w_final_estimada_rad_s'] is not None else 'Sin estimación'
        lines.append(f"| {r['ensayo']} | {r['w_previa_real_rad_s']:.3f} | {latency} | {final_speed} |")
    lines += ['', result['criterio_frenado']+'.', result['criterio_inversion']+'.', '',
        'Los tiempos se miden desde la publicación de la nueva orden, usando',
        'reloj simulado. La velocidad se estima con regresión local del yaw real.',
        'El suavizado usa datos anteriores y posteriores: estos tiempos son',
        'descriptivos, con incertidumbre de al menos el orden de la semiventana,',
        'y no latencias exactas del actuador. «No observado» significa que no',
        'se confirmó el umbral dentro de la ventana registrada.', '',
        'Donde faltan tres muestras en la ventana de derivación no se estima',
        'velocidad: la curva queda interrumpida y esos puntos no pueden confirmar',
        'un umbral. Se guardan recuentos válidos y el instante de la estimación final.', '',
        'Una ejecución por condición. No se ajustaron pesos ni parámetros físicos,',
        'y estos ensayos no estiman la tasa de éxito de navegación.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
