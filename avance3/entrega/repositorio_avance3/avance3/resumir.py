"""Exporta métricas comparables y resultados por episodio desde la evidencia del monitor."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean
from math import isfinite
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from metricas_evaluacion import comparar, resumir


METHODS = ('astar_perfecto', 'astar_desactualizado', 'difuso_continuo', 'difuso_discreto', 'dqn')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--horas', nargs=3, type=float, metavar=('ASTAR', 'DIFUSO', 'DQN'),
                        help='Estimaciones de horas de diseño aportadas por el equipo')
    args = parser.parse_args()
    root = args.root
    hours_path = root / 'horas_diseno.json'
    if args.horas is not None:
        if any(not isfinite(value) or value < 0 for value in args.horas):
            parser.error('Las horas deben ser números finitos y no negativos')
        hours_path.write_text(json.dumps(dict(zip(('astar', 'difuso', 'dqn'), args.horas)),
                                         indent=2) + '\n', encoding='utf-8')
    hours = read_json(hours_path) if hours_path.exists() else {}
    effort_path = root / 'esfuerzo_diseno.json'
    effort = read_json(effort_path) if effort_path.exists() else {}
    expected = None
    result = []
    all_episodes = []
    dqn_rows = []
    for method in METHODS:
        progress = root / method / 'progreso.json'
        rows = []
        count = 20
        if progress.exists():
            protocol = read_json(progress.with_name('protocolo.json'))
            for file in ('avance3/evaluar.py', 'avance3/evaluar_wsl.sh'):
                protocol['hashes'].pop(file, None)
            common = {k: v for k, v in protocol.items() if k not in ('metodo', 'hash_rutas')}
            if expected is not None and common != expected:
                raise ValueError(f'{method} no comparte el protocolo de los demás métodos')
            expected = common
            scenarios = {scene['episodio']: scene for scene in protocol['escenarios']}
            count = len(scenarios)
            rows = read_json(progress)['episodios']
            for row in rows:
                if row['episodio'] not in scenarios or row['semilla'] != protocol['semilla']:
                    raise ValueError(f'El lote {method} contiene un episodio fuera del protocolo')
                raw = read_json(root / row['resultado_path'])
                if any(row[key] != raw[key] for key in raw):
                    raise ValueError(f'La evidencia de {method} cambió en el episodio {row["episodio"]}')
                scenario = scenarios[row['episodio']]
                if raw['metodo'] != method or any(raw['configuracion'][key] != value
                                                  for key, value in scenario.items() if key != 'estado'):
                    raise ValueError(f'Gazebo ejecutó una escena distinta en {method}/{row["episodio"]}')
        summary = resumir(rows, count)
        plans = [r['tiempo_planificacion_ms'] for r in rows if 'tiempo_planificacion_ms' in r]
        tracking_rows = [r for r in rows if r.get('estado') == 'ruta']
        tracking_ms = resumir(tracking_rows, count)['tiempo_decision_medio_ms'] if tracking_rows else None
        dqn_pass = summary.pop('cumple_umbral_70_pct')
        family = method.split('_')[0]
        estimate = effort.get(family, {})
        result.append({'metodo': method, **summary, 'planificacion_media_ms': mean(plans) if plans else None,
                       'pure_pursuit_medio_ms': tracking_ms,
                       'episodios_sin_ruta': sum(r.get('estado') == 'sin_ruta' for r in rows) if plans else None,
                       'esfuerzo_diseno_h': hours.get(family),
                       'dias_referidos_equipo': estimate.get('dias_referidos'),
                       'alcance_estimacion_equipo': estimate.get('detalle'),
                       'cumple_dqn_70_pct': dqn_pass if method == 'dqn' else None})
        fields = ('semilla', 'episodio', 'ejecucion_id', 'resultado', 'episodio_valido', 'pasos',
                  'longitud_trayectoria_m', 'tiempo_simulado_s', 'decisiones_con_tiempo',
                  'tiempo_decision_medio_ms', 'tiempo_planificacion_ms', 'episodio_mapa', 'resultado_path')
        all_episodes.extend({'metodo': method, **{field: row.get(field) for field in fields}} for row in rows)
        if method == 'dqn':
            dqn_rows = rows
    write_csv(root / 'comparacion.csv', result)
    if all_episodes:
        write_csv(root / 'episodios.csv', all_episodes)
    gym_path = root / 'dqn/gym.json'
    gap = None
    if gym_path.exists() and dqn_rows:
        gym = read_json(gym_path)
        if gym['semilla'] != expected['semilla']:
            raise ValueError('La semilla de evaluación Gymnasium difiere')
        pairs = comparar(dqn_rows, gym)
        write_csv(root / 'brecha_por_episodio.csv', pairs)
        gym_success = sum(r['gym_resultado'] == 'meta' for r in pairs)
        gazebo_success = sum(r['gazebo_resultado'] == 'meta' for r in pairs)
        gap = {'episodios_pareados': len(pairs), 'exitos_gym': gym_success, 'exitos_gazebo': gazebo_success,
               'gym_menos_gazebo_pp': 100 * (gym_success - gazebo_success) / len(pairs)}
    data = {'semilla': expected['semilla'] if expected else None,
            'comparacion_completa': all(r['muestra_completa'] for r in result),
            'brecha_dqn': gap, 'metodos': result}
    (root / 'resumen.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(data, indent=2))


if __name__ == '__main__':
    main()
