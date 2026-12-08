"""Ajuste descriptivo de giro de primer orden; no modifica Gym ni la política."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def response(t, tau, delay):
    elapsed = np.maximum(0., t-delay)
    return elapsed-tau*(-np.expm1(-elapsed/tau))


def fit(traces):
    # Ganancia analítica para cada pareja tau/retardo; misma ponderación
    # por muestra. Es un modelo fenomenológico, no identificación de inercias.
    t = np.concatenate([r['t'] for r in traces])
    y = np.concatenate([r['y']/r['w'] for r in traces])
    best = None
    for delay in np.linspace(0, .25, 26):
        for tau in np.linspace(.02, 2., 199):
            basis = response(t, tau, delay)
            gain = float(np.clip(np.dot(basis, y)/np.dot(basis, basis), .5, 1.5))
            mse = float(np.mean((gain*basis-y)**2))
            if best is None or mse < best[0]:
                best = mse, {'tau_s': float(tau), 'retardo_s': float(delay), 'ganancia': gain}
    return best[1]


def predict(trace, parameters):
    return trace['w']*parameters['ganancia']*response(trace['t'], parameters['tau_s'], parameters['retardo_s'])


def main():
    root = Path(sys.argv[1])
    traces, hashes = [], []
    substitutions = json.loads((root/'sustituciones.json').read_text()) if (root/'sustituciones.json').exists() else {}
    for repeat in range(1, 4):
        for direction in ('cerrado_izquierda', 'cerrado_derecha'):
            run = root/substitutions.get(f'{repeat}/{direction}', f'repeticion_{repeat}')
            hashes.append(hashlib.sha256((run/'modelo_evaluado.sdf').read_bytes()).hexdigest())
            summary = json.loads((run/'resumen.json').read_text())
            matching = [r for r in summary if r['ensayo'] == direction]
            if len(matching) != 1:
                raise ValueError('Ensayo ausente o duplicado')
            result = matching[0]
            folder = run/result['ensayo']
            if (folder/'registro_incompleto.json').exists():
                raise ValueError('No se admite una traza marcada como incompleta')
            with (folder/'muestras.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            t = np.array([float(r['tiempo_s']) for r in rows])
            if len(t) != result['muestras'] or len(t) < 20 or t[-1] < 2.85 or np.any(np.diff(t) <= 0):
                raise ValueError('Traza incompleta o desordenada')
            manifest = json.loads((folder/'escenario_actual.json').read_text())
            yaw0 = manifest['robot_medido']['yaw_rad']
            y = np.unwrap(np.array([float(r['real_yaw']) for r in rows])-yaw0)
            odom = np.unwrap(np.array([float(r['odom_yaw']) for r in rows])-yaw0)
            traces.append({'repeticion': repeat, 'sentido': result['ensayo'], 't': t,
                'y': y, 'odom': odom, 'w': result['w_orden_rad_s'], 'resultado': result,
                'ejecucion_id': manifest['ejecucion_id']})
    if len(set(hashes)) != 1 or len({r['ejecucion_id'] for r in traces}) != 6:
        raise ValueError('Modelo cambiado o ejecución duplicada durante el lote')
    figure, axes = plt.subplots(3, 2, figsize=(12, 11), constrained_layout=True)
    results, models = [], {}
    for direction in ('cerrado_izquierda', 'cerrado_derecha'):
        group = [r for r in traces if r['sentido'] == direction]
        models[direction] = fit(group)
    for trace in traces:
        parameters = fit([trace])
        training = [r for r in traces if r['sentido'] == trace['sentido'] and r is not trace]
        heldout = predict(trace, fit(training))
        fitted = predict(trace, parameters)
        ideal = trace['w']*trace['t']
        rmse = lambda a: float(np.sqrt(np.mean((a-trace['y'])**2)))
        results.append({'repeticion': trace['repeticion'], 'sentido': trace['sentido'],
            'ejecucion_id': trace['ejecucion_id'], 'parametros': parameters,
            'rmse_ajuste_rad': rmse(fitted), 'rmse_validacion_otras_repeticiones_rad': rmse(heldout),
            'rmse_cinematica_ideal_rad': rmse(ideal),
            'error_yaw_final_rad': trace['resultado']['error_yaw_final_rad'],
            'error_pos_final_m': trace['resultado']['error_pos_final_m']})
        ax = axes[trace['repeticion']-1, 0 if trace['sentido'].endswith('izquierda') else 1]
        ax.plot(trace['t'], trace['y'], label='Pose real')
        ax.plot(trace['t'], trace['odom'], '--', label='Odometría')
        ax.plot(trace['t'], heldout, ':', linewidth=2, label='Modelo ajustado con otras 2 pruebas')
        ax.set(title=f"{trace['sentido']} · repetición {trace['repeticion']}",
               xlabel='Tiempo simulado (s)', ylabel='Cambio de yaw (rad)')
        ax.grid(alpha=.25)
        ax.legend(fontsize=7)
    figure.savefig(root/'respuesta_angular.png', dpi=140)
    plt.close(figure)
    report = {'modelo_sha256': hashes[0], 'modelo': 'w_real_dot=(ganancia*w_orden-w_real)/tau, con retardo puro',
              'estado': 'candidato descriptivo; no integrado en entrenamiento', 'ensayos': results,
              'ajuste_conjunto_por_sentido': models,
              'limites': ['Solo arranque desde reposo, v=0.05 y w=+/-1.2 durante 3 s.',
                         'Tres repeticiones por sentido; no representan todas las condiciones de navegación.',
                         'Tau, ganancia y retardo no se identifican de forma única con estas trazas.',
                         'No modela error lineal ni deriva completa de odometría; no cambia la política.']}
    (root/'ajuste_angular.json').write_text(json.dumps(report, indent=2)+'\n')
    lines = ['# Repeticiones y respuesta angular', '',
             'Tres ejecuciones independientes por sentido, con el mismo modelo físico.',
             'La segunda ejecución invierte el orden de los sentidos. Cada ensayo conserva',
             'su manifiesto, CSV y UUID. No se sobrescriben registros de otras ejecuciones.', '',
             '| Repetición | Sentido | Error yaw final (rad) | tau ajustada (s) | Ganancia | RMSE ideal (rad) | RMSE validación entre repeticiones (rad) |',
             '|---:|---|---:|---:|---:|---:|---:|']
    for r in results:
        p = r['parametros']
        lines.append(f"| {r['repeticion']} | {r['sentido']} | {r['error_yaw_final_rad']:.3f} | {p['tau_s']:.2f} | {p['ganancia']:.3f} | {r['rmse_cinematica_ideal_rad']:.3f} | {r['rmse_validacion_otras_repeticiones_rad']:.3f} |")
    lines += ['', 'El modelo candidato de primer orden se contrasta dejando una repetición',
              'fuera del ajuste en cada sentido. Esto comprueba consistencia entre estas',
              'repeticiones; no valida cambios de acción ni generalización a navegación.', '',
              '## Parámetros conjuntos', '', '```json', json.dumps(models, indent=2), '```', '',
              '## Límites', '']
    lines += ['- '+s for s in report['limites']]
    lines += ['', 'El paso siguiente es validar cambios entre acciones y las otras velocidades',
              'antes de incorporar esta dinámica al entrenamiento. La evaluación formal',
              'de navegación sigue pendiente con el monitor de pose real.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
