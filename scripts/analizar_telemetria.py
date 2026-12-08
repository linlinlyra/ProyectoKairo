"""Empareja decisiones con su estado exacto y contrasta scan con pose real."""
import bisect
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from kairo_gym.env import KairoEnv


def nearest(rows, times, timestamp, tolerance=30_000_000):
    index = bisect.bisect_left(times, timestamp)
    candidates = [i for i in (index-1, index) if 0 <= i < len(rows)]
    if not candidates:
        return None
    best = min(candidates, key=lambda i: abs(times[i]-timestamp))
    return rows[best] if abs(times[best]-timestamp) <= tolerance else None


def main():
    root = Path(sys.argv[1])
    records = [json.loads(line) for line in (root/'telemetria.jsonl').read_text().splitlines()]
    scenario = json.loads((root/'simulacion/escenario_actual.json').read_text())
    start = scenario['publicar_desde_ns']
    decisions = [r for r in records if r['tipo'] == 'decision' and r['decision_ns'] >= start]
    states = [r for r in records if r['tipo'] == 'estado' and r['ejecucion_id'] == scenario['ejecucion_id']]
    world = sorted([r for r in records if r['tipo'] == 'mundo' and r['modelo'] == 'Kairo'], key=lambda r: r['stamp_ns'])
    scans = sorted([r for r in records if r['tipo'] == 'scan'], key=lambda r: r['stamp_ns'])
    wt, st = [r['stamp_ns'] for r in world], [r['stamp_ns'] for r in scans]
    env = KairoEnv(sigma_dist=0, sigma_pos=0, sigma_yaw=0)
    env.reset(options={'escenario': scenario})
    paired, errors = [], []
    for decision in decisions:
        matches = [s for s in states if s['estado'] == decision['estado'] and
                   s['publicacion_ns'] <= decision['decision_ns']]
        if not matches:
            continue
        state = max(matches, key=lambda s: s['publicacion_ns'])
        # Values match exactly, with source publication preceding the decision.
        row = {**decision, 'scan_ns': state['scan_ns'],
               'edad_observacion_s': (decision['decision_ns']-state['scan_ns'])*1e-9}
        actual = nearest(world, wt, state['odom_ns'])
        if actual:
            row['error_odom_pos_m'] = float(np.linalg.norm(np.array(actual['pose'][:2])-state['pose_odom_mundo'][:2]))
            row['pose_real'] = actual['pose']
        paired.append(row)
    for scan in scans:
        if scan['stamp_ns'] < start:
            continue
        actual = nearest(world, wt, scan['stamp_ns'])
        if not actual or any(r is None for r in scan['rangos']):
            continue
        env.pose = np.array(actual['pose'])
        env._sense()
        angles = scan['angulo_min']+np.arange(len(scan['rangos']))*scan['incremento']
        ranges = np.array(scan['rangos'])
        minimum = float(np.min(np.hypot(-.032+ranges*np.cos(angles), ranges*np.sin(angles))))
        errors.append(abs(minimum-env.nearest_center))
    def stats(values):
        return {'n': len(values), 'media': float(np.mean(values)), 'p95': float(np.percentile(values, 95)),
                'max': float(max(values))} if values else {'n': 0}
    result = {'registros_por_tipo': dict(Counter(r['tipo'] for r in records)),
              'decisiones': len(decisions), 'decisiones_emparejadas': len(paired),
              'edad_observacion_s': stats([r['edad_observacion_s'] for r in paired]),
              'error_odom_pos_m': stats([r['error_odom_pos_m'] for r in paired if 'error_odom_pos_m' in r]),
              'error_absoluto_scan_pose_real_m': stats(errors),
              'alcance': 'Un episodio diagnóstico; no mide tasa de éxito. Pose real para análisis y evaluación, no entrada de la red.'}
    (root/'decisiones_emparejadas.json').write_text(json.dumps(paired, indent=2)+'\n')
    (root/'analisis.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    if not decisions or len(paired) != len(decisions) or not errors:
        raise RuntimeError('Telemetría incompleta: revisar registro antes de interpretar métricas')


if __name__ == '__main__':
    main()
