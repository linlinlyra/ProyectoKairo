"""Predicción sin reajuste: modelo angular congelado frente a cambios de acción."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def predict(times, commands, parameters):
    times = np.asarray(times, dtype=float)
    if np.any(times < 0) or np.any(np.diff(times) < 0):
        raise ValueError('Tiempos no negativos y ordenados')
    mean_tau = sum(p['tau_s'] for p in parameters.values())/len(parameters)
    events = []
    for command in commands:
        w = command['w']
        p = parameters['cerrado_izquierda' if w > 0 else 'cerrado_derecha'] if w else {'tau_s': mean_tau, 'retardo_s': 0., 'ganancia': 1.}
        events.append((command['tiempo_s']+p['retardo_s'], w*p['ganancia'], p['tau_s']))
    events.sort(key=lambda e: e[0])
    yaw, omega, now, target, tau, event_index = 0., 0., 0., 0., mean_tau, 0
    output = []
    def advance(dt, angle, speed, requested, constant):
        decay = np.exp(-dt/constant)
        return (angle+requested*dt+(speed-requested)*constant*(1-decay),
                requested+(speed-requested)*decay)
    for t in times:
        while event_index < len(events) and events[event_index][0] <= t:
            event_time, next_target, next_tau = events[event_index]
            yaw, omega = advance(event_time-now, yaw, omega, target, tau)
            now, target, tau = event_time, next_target, next_tau
            event_index += 1
        yaw, omega = advance(t-now, yaw, omega, target, tau)
        now = t
        output.append(yaw)
    return np.array(output)


def ideal(times, commands):
    return sum(command['w']*(np.maximum(0., times-command['tiempo_s'])-
               np.maximum(0., times-commands[i+1]['tiempo_s']) if i+1 < len(commands)
               else np.maximum(0., times-command['tiempo_s'])) for i, command in enumerate(commands))


def main():
    root = Path(sys.argv[1])
    frozen = json.loads((root/'modelo_angular_congelado.json').read_text())
    if hashlib.sha256((root/'modelo_evaluado.sdf').read_bytes()).hexdigest() != frozen['modelo_sha256']:
        raise ValueError('El modelo físico cambió respecto al ajuste')
    parameters = frozen['ajuste_conjunto_por_sentido']
    summary = json.loads((root/'resumen.json').read_text())
    if len(summary) != 2 or {r['secuencia'] for r in summary} != {1, 2}:
        raise ValueError('Se requieren las dos secuencias completas')
    fig, axes = plt.subplots(2, 1, figsize=(11, 9), constrained_layout=True)
    results = []
    for record, ax in zip(summary, axes):
        folder = root/f"secuencia_{record['secuencia']}"
        if (folder/'registro_incompleto.json').exists():
            raise ValueError('Traza marcada como incompleta')
        commands = json.loads((folder/'ordenes.json').read_text())
        manifest = json.loads((folder/'escenario_actual.json').read_text())
        with (folder/'muestras.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        t = np.array([float(r['tiempo_s']) for r in rows])
        if len(t) < 30 or t[-1] < 3.85 or np.any(np.diff(t) <= 0):
            raise ValueError('Cobertura temporal insuficiente')
        y = np.unwrap(np.array([float(r['real_yaw']) for r in rows])-manifest['robot_medido']['yaw_rad'])
        prediction, baseline = predict(t, commands, parameters), ideal(t, commands)
        error = prediction-y
        rmse, ideal_rmse = float(np.sqrt(np.mean(error**2))), float(np.sqrt(np.mean((baseline-y)**2)))
        maximum = float(np.max(np.abs(error)))
        accepted = rmse <= .15 and maximum <= .30 and rmse < ideal_rmse
        result = {'secuencia': record['secuencia'], 'acciones': record['acciones'],
            'muestras': len(t), 'rmse_modelo_rad': rmse, 'rmse_ideal_rad': ideal_rmse,
            'max_error_modelo_rad': maximum, 'cumple_criterio': accepted,
            'error_pos_odom_final_m': float(rows[-1]['error_pos_m'])}
        results.append(result)
        ax.plot(t, y, label='Pose real')
        ax.plot(t, prediction, '--', label='Modelo congelado')
        ax.plot(t, baseline, ':', label='Cinemática ideal')
        for command in commands:
            ax.axvline(command['tiempo_s'], color='gray', alpha=.3)
            ax.text(command['tiempo_s']+.025, .97, f"a{command['accion']}", transform=ax.get_xaxis_transform(), va='top')
        ax.set(title=f"Secuencia {record['secuencia']}: {record['acciones']}", xlabel='Tiempo simulado (s)', ylabel='Cambio de yaw (rad)')
        ax.grid(alpha=.2)
        ax.legend()
    fig.savefig(root/'transiciones.png', dpi=140)
    plt.close(fig)
    result = {'criterio': 'Ambas secuencias: RMSE <=0.15 rad, máximo <=0.30 rad y RMSE menor que ideal.',
        'parametros_reajustados': False, 'validado_en_estas_secuencias': all(r['cumple_criterio'] for r in results),
        'secuencias': results, 'limite': 'Dos pruebas de 4 s; no valida toda la dinámica ni la navegación.'}
    (root/'validacion.json').write_text(json.dumps(result, indent=2)+'\n')
    lines = ['# Validación de transiciones entre acciones', '',
        'Se usaron las cinco acciones originales en dos secuencias de 4 s,',
        'con segmentos de 0,8 s y sin parar entre segmentos. Modelo angular',
        'congelado a partir de arranques desde reposo; no se reajustó con estas pruebas.', '',
        '| Secuencia | RMSE ideal (rad) | RMSE modelo (rad) | Error máximo modelo (rad) | Cumple |',
        '|---:|---:|---:|---:|---|']
    for r in results:
        lines.append(f"| {r['secuencia']} | {r['rmse_ideal_rad']:.3f} | {r['rmse_modelo_rad']:.3f} | {r['max_error_modelo_rad']:.3f} | {'Sí' if r['cumple_criterio'] else 'No'} |")
    lines += ['', result['criterio'], '',
        'El estado de velocidad angular se conserva al cambiar de acción; solo',
        'cambian su objetivo, tau y ganancia según el signo de la orden. El retardo',
        'puro se aplica a cada cambio de objetivo. Para los arcos suaves se usan',
        'los parámetros del mismo signo estimados con giros cerrados: esto es una',
        'hipótesis que estas pruebas contrastan, no una calibración previa.', '',
        '**Resultado:** '+('cumple el criterio en estas dos secuencias.' if result['validado_en_estas_secuencias'] else 'no cumple el criterio de validación; no integrar este modelo como dinámica validada.'), '',
        'La pose real es referencia de análisis, no entrada de la red. No se',
        'modificaron pesos ni se midió una nueva tasa de éxito de navegación.',
        'La respuesta lineal y la deriva odométrica completa siguen fuera de este',
        'modelo angular. Solo hay una ejecución por secuencia.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
