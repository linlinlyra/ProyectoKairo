"""Análisis descriptivo de órdenes y velocidades observadas; no ajusta pesos."""
import csv
import json
import math
from pathlib import Path
import sys
from collections import Counter

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np


def velocidad_intervalo(times, xs, ys, yaws, start, end):
    if end-start < .04 or start < times[0] or end > times[-1]:
        return None
    x0, x1 = np.interp([start, end], times, xs)
    y0, y1 = np.interp([start, end], times, ys)
    a0, a1 = np.interp([start, end], times, yaws)
    mid = (a0+a1)/2
    return (float(((x1-x0)*math.cos(mid)+(y1-y0)*math.sin(mid))/(end-start)),
            float((a1-a0)/(end-start)))


def main():
    root = Path(sys.argv[1])
    summary = json.loads((root/'resumen.json').read_text())
    if len(summary['repeticiones']) != 3 or len({r['ejecucion_id'] for r in summary['repeticiones']}) != 3:
        raise ValueError('Se necesitan tres repeticiones con UUID distintos')
    analyses = []
    fig, axes = plt.subplots(3, 3, figsize=(15, 11), constrained_layout=True)
    for index, repetition in enumerate(summary['repeticiones']):
        folder = root/f"repeticion_{repetition['repeticion']}"
        result = json.loads((folder/'resultado.json').read_text())
        origin = result['inicio_evaluacion_sim_ns']
        finish = origin+round(result['tiempo_simulado_s']*1e9)
        traces = [json.loads(line) for line in (folder/'traza.jsonl').read_text().splitlines()]
        world = sorted({s['ns']: s for s in traces if s['tipo'] == 'mundo'
                        and origin-200_000_000 <= s['ns'] <= finish+50_000_000}.values(), key=lambda s: s['ns'])
        prior = [s for s in traces if s['tipo'] == 'accion' and s['decision_ns'] < origin]
        commands = ([prior[-1]] if prior and origin-prior[-1]['decision_ns'] < 200_000_000 else [])
        commands += [s for s in traces if s['tipo'] == 'accion' and origin <= s['decision_ns'] <= finish]
        scans = [s for s in traces if s['tipo'] == 'scan' and origin <= s['ns'] <= finish]
        states = [s for s in traces if s['tipo'] == 'estado' and s.get('ejecucion_id') == repetition['ejecucion_id']]
        if len(world) < 10 or not commands or not scans or not states:
            raise ValueError('Trazas insuficientes')
        if any(s['fuente_pose'] != 'mundo_idealizado' for s in states):
            raise ValueError('Fuente de localización incorrecta')
        t = np.array([(s['ns']-origin)*1e-9 for s in world])
        x, y = (np.array([s[k] for s in world]) for k in ('x', 'y'))
        yaw = np.unwrap([s['yaw'] for s in world])
        rows = []
        for i, cmd in enumerate(commands):
            start = max(0., (cmd['decision_ns']-origin)*1e-9)
            end = min(start+.2, (commands[i+1]['decision_ns']-origin)*1e-9
                      if i+1 < len(commands) else result['tiempo_simulado_s'], t[-1])
            velocity = velocidad_intervalo(t, x, y, yaw, start, end)
            if velocity is None:
                continue
            v, w = velocity
            scan = min(scans, key=lambda s: abs(s['ns']-cmd['decision_ns']))
            rows.append({'tiempo_s': start, 'fin_intervalo_s': end, 'accion': cmd['accion'],
                'v_orden_m_s': cmd['v'], 'w_orden_rad_s': cmd['w'],
                'v_real_media_m_s': v, 'w_real_media_rad_s': w,
                'sentido_angular_opuesto': abs(w) > .1 and abs(cmd['w']) >= .5 and w*cmd['w'] < 0,
                'min_centro_m': scan['min_centro_m'], 'bearing_min_rad': scan['bearing_min_rad'],
                'rango_frontal_estado_m': cmd['estado'][2]*2})
        if not rows:
            raise ValueError('No hay intervalos con cobertura de pose')
        with (folder/'acciones_y_respuesta.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        switches = []
        for previous, current in zip(rows, rows[1:]):
            if previous['w_orden_rad_s']*current['w_orden_rad_s'] < 0:
                switches.append({'tiempo_s': current['tiempo_s'],
                    'orden_anterior': previous['w_orden_rad_s'], 'orden_nueva': current['w_orden_rad_s'],
                    'respuesta_media_nueva': current['w_real_media_rad_s']})
        closest = min(scans, key=lambda s: s['min_centro_m'])
        analysis = {'repeticion': index+1, 'resultado': result['resultado'],
            'tiempo_s': result['tiempo_simulado_s'], 'acciones_registradas': len(commands),
            'acciones_por_indice': dict(Counter(s['accion'] for s in commands)),
            'intervalos_medidos': len(rows),
            'intervalos_giro_opuesto': sum(r['sentido_angular_opuesto'] for r in rows),
            'inversiones_ordenadas': switches, 'ultimas_acciones': rows[-5:],
            'min_centro_m': closest['min_centro_m'], 'bearing_min_grados': math.degrees(closest['bearing_min_rad']),
            'orden_cero_entre_acciones': any(s['v'] == 0 and s['w'] == 0 for s in commands)}
        analyses.append(analysis)
        scene = result['configuracion']
        ax = axes[index, 0]
        for obj in scene['obstaculos']:
            ax.add_patch(Circle((obj['x'], obj['y']), .075, color='gray', alpha=.6))
            ax.add_patch(Circle((obj['x'], obj['y']), .205, fill=False, color='gray', linestyle=':', alpha=.5))
        ax.plot(x, y, label='Pose real')
        ax.scatter([x[0], x[-1], scene['meta']['x']], [y[0], y[-1], scene['meta']['y']],
                   c=['green', 'red', 'blue'], s=30)
        ax.set(xlim=(-1, 1), ylim=(-1, 1), aspect='equal', xlabel='x (m)', ylabel='y (m)',
               title=f"Repetición {index+1}: {result['resultado']}")
        ax.grid(alpha=.2)
        ax = axes[index, 1]
        tr = [r['tiempo_s'] for r in rows]
        ax.step(tr, [r['w_orden_rad_s'] for r in rows], where='post', label='Orden ω')
        ax.plot(tr, [r['w_real_media_rad_s'] for r in rows], '.-', label='ω real media por intervalo')
        ax.axhline(0, color='gray', linewidth=.6)
        ax.set(xlabel='Tiempo del episodio (s)', ylabel='rad/s')
        ax.legend(fontsize=8)
        ax.grid(alpha=.2)
        ax = axes[index, 2]
        ax.plot([(s['ns']-origin)*1e-9 for s in scans], [s['min_centro_m'] for s in scans], label='Mínimo LiDAR al centro')
        ax.plot(tr, [r['rango_frontal_estado_m'] for r in rows], label='Sector frontal observado')
        ax.axhline(.13, linestyle='--', color='red', label='Criterio de colisión')
        ax.set(xlabel='Tiempo del episodio (s)', ylabel='Distancia (m)')
        ax.legend(fontsize=8)
        ax.grid(alpha=.2)
    fig.savefig(root/'diagnostico_colision.png', dpi=140)
    plt.close(fig)
    output = {'repeticiones': analyses,
        'metodo_velocidad': 'Desplazamiento/yaw real medio durante hasta 0.2 s tras cada orden; yaw desenvuelto e interpolación lineal.',
        'alcance': 'Observación descriptiva, no medida causal de frenado ni prueba formal de éxito.'}
    (root/'analisis.json').write_text(json.dumps(output, indent=2)+'\n')
    lines = ['# Reproducción de la colisión 4070/3', '',
        'Tres repeticiones con política congelada y localización idealizada. Física y acciones originales.', '',
        '| Repetición | Resultado | Tiempo (s) | Intervalos con giro opuesto a la orden |', '|---:|---|---:|---:|']
    for a in analyses:
        lines.append(f"| {a['repeticion']} | {a['resultado']} | {a['tiempo_s']:.3f} | {a['intervalos_giro_opuesto']}/{a['intervalos_medidos']} |")
    lines += ['', 'Las velocidades reales son medias de intervalos de hasta 0,2 s, no velocidades instantáneas.',
        'Se considera sentido opuesto cuando |ω real| > 0,1 rad/s, |ω ordenada| ≥ 0,5 rad/s y los signos difieren.',
        'La discrepancia puede reflejar dinámica, deslizamiento y desfase; no permite separar sus causas.',
        'Las acciones originales siempre ordenan avance (0,05 o 0,15 m/s); ninguna es una parada.',
        'Por ello no se mide aquí un ensayo de frenado hasta cero. La parada final/desactivación del monitor',
        'ocurre al terminar el episodio y no representa una decisión de frenado de la política.',
        'Colisión significa el criterio LiDAR < 0,13 m al centro, no un sensor de contacto.',
        'Los círculos punteados del gráfico indican radio de cilindro 0,075 m + umbral 0,13 m, solo como referencia geométrica.',
        'Las trazas y CSV conservan acciones, distancias, orientación y movimiento para examinar los cambios de sentido.',
        'No se modificaron pesos, modelo ni configuración predeterminada. No se usó la semilla de prueba 4090.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
