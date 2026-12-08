"""Contrasta geometría y trayectorias del lote sin modificar pesos ni repetir casos."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np
from kairo_gym.env import KairoEnv
from kairo_gym.policy import NumpyPolicy


def read_csv(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lote', type=Path)
    args = parser.parse_args()
    root = args.lote
    policy = NumpyPolicy(root / 'politica_evaluada.npz')
    records = read_csv(root / 'episodios.csv')
    if len(records) != 20 or len({r['episodio'] for r in records}) != 20:
        raise ValueError('Se requiere un lote completo de veinte episodios distintos')
    fig, axes = plt.subplots(4, 5, figsize=(18, 14), constrained_layout=True)
    report = []
    for record, ax in zip(records, axes.flat):
        episode = int(record['episodio'])
        scenario = json.loads((root / 'simulacion' / f'episodio_{episode:03d}_seed_2027.json').read_text())
        evidence = root / 'simulacion/evaluaciones/dqn' / record['ejecucion_id']
        trajectory = read_csv(evidence / 'trayectoria.csv')
        decisions = read_csv(evidence / 'decisiones.csv')
        times = np.array([float(r['stamp_sim_ns']) for r in trajectory])
        poses = np.array([[float(r[k]) for k in ('x_m', 'y_m', 'yaw_rad')] for r in trajectory])
        env = KairoEnv(sigma_dist=0, sigma_pos=0, sigma_yaw=0)
        env.reset(seed=2027, options={'escenario': scenario})
        errors = []
        for sample in decisions:
            stamp = int(sample['stamp_scan_ns'])
            if stamp < times[0] or stamp > times[-1]:
                continue
            i = int(np.argmin(np.abs(times-stamp)))
            if abs(times[i]-stamp) > 30_000_000:
                continue
            env.pose = poses[i].copy()
            env._sense()
            errors.append(float(sample['min_centro_m'])-env.nearest_center)
        # Reproduce the evaluator's geometric/noise seeds; this is a replay,
        # not a new sample or a replacement for the stored evaluation.
        env = KairoEnv(**policy.metadata.get('noise', {}))
        obs, _ = env.reset(seed=2027+episode, options={'semilla_escenario': 2027, 'episodio': episode})
        ideal = [env.pose.copy()]
        for _ in range(300):
            obs, _, terminated, truncated, info = env.step(policy.act(obs))
            ideal.append(env.pose.copy())
            if terminated or truncated:
                break
        ideal = np.array(ideal)
        final = poses[-1, :2]
        clearances = {'pared': float(1-np.max(np.abs(final)))}
        for obstacle in scenario['obstaculos']:
            clearances[obstacle['nombre']] = float(np.linalg.norm(final-np.array([obstacle['x'], obstacle['y']]))-.075)
        nearest = min(clearances, key=clearances.get)
        ax.set(xlim=(-1, 1), ylim=(-1, 1), aspect='equal',
               title=f"{episode}: Gazebo {record['resultado']}")
        for obstacle in scenario['obstaculos']:
            ax.add_patch(Circle((obstacle['x'], obstacle['y']), .075, color='gray'))
            ax.add_patch(Circle((obstacle['x'], obstacle['y']), .205, fill=False, color='gray', alpha=.25))
        ax.plot(ideal[:, 0], ideal[:, 1], '--', color='tab:blue', label='Gym (replay)')
        ax.plot(poses[:, 0], poses[:, 1], color='tab:orange', label='Gazebo')
        ax.plot(poses[0, 0], poses[0, 1], 'ko', ms=3)
        ax.plot(poses[-1, 0], poses[-1, 1], 'x', color='red')
        ax.add_patch(Circle((scenario['meta']['x'], scenario['meta']['y']), .15, color='green', alpha=.2))
        ax.grid(alpha=.2)
        report.append({'episodio': episode, 'resultado_gazebo': record['resultado'],
                       'resultado_replay_gym': info['resultado'], 'muestras_geometria': len(errors),
                       'objeto_cercano_segun_odom': nearest,
                       'holgura_final_segun_odom_m': clearances[nearest],
                       'error_mediano_scan_m': float(np.median(errors)) if errors else None,
                       'error_absoluto_p95_scan_m': float(np.percentile(np.abs(errors), 95)) if errors else None,
                       'pose_final_gazebo': poses[-1].tolist()})
    axes.flat[0].legend(fontsize=7)
    fig.suptitle('Mismos escenarios y pesos: trayectoria registrada frente a replay cinemático')
    fig.savefig(root / 'trayectorias_transferencia.png', dpi=140)
    plt.close(fig)
    (root / 'diagnostico_transferencia.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
