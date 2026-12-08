"""Compara los cinco sensores y el estado en tres poses, con ruido desactivado."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys

import numpy as np
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan, Range
from std_msgs.msg import Float64MultiArray

from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios
from kairo_control.estado import stamp_ns
from kairo_gym import KairoEnv


def main():
    salida = Path(sys.argv[1])
    reporte = Path(sys.argv[2])
    rclpy.init()
    node = GestorEpisodios()
    ranges = [None] * 5
    scans = {}
    states = []

    def scan_cb(msg):
        scans[stamp_ns(msg.header.stamp)] = msg
        if len(scans) > 30:
            del scans[min(scans)]

    node.create_subscription(LaserScan, '/scan', scan_cb, qos_profile_sensor_data)
    for i in range(5):
        node.create_subscription(Range, f'/rango_{i}',
            lambda msg, i=i: ranges.__setitem__(i, (stamp_ns(msg.header.stamp), msg.range)), 10)
    node.create_subscription(Float64MultiArray, '/estado_kairo', lambda msg: states.append(list(msg.data)), 10)
    results = []
    env = KairoEnv(sigma_dist=0., sigma_pos=0., sigma_yaw=0.)
    try:
        for episode, pose in enumerate([(0., 0., 0.), (.2, -.2, math.pi/2), (-.3, .3, -math.pi/3)], 1):
            scene = crear_escenario(42, episode)
            scene['robot'].update(x=pose[0], y=pose[1], yaw_rad=pose[2])
            scene['meta'] = {'x': .7, 'y': .1}
            obstacles = [(-.65, 0.), (-.6, -.6), (.6, -.6), (-.6, .6), (.6, .6), (0., -.7)]
            for obstacle, pos in zip(scene['obstaculos'], obstacles):
                obstacle['x'], obstacle['y'] = pos
            applied = node.aplicar(scene, salida)
            states.clear()

            def ready():
                if any(item is None or item[0] < applied['publicar_desde_ns'] for item in ranges):
                    return False
                stamp = ranges[0][0]
                return (all(item[0] == stamp for item in ranges) and stamp in scans and states and
                        min(abs(p[0]-stamp) for p in node.robot_history) <= 30_000_000 and
                        max(abs(states[-1][i]*2-ranges[i][1]) for i in range(5)) < 1e-5)

            node.esperar(ready, timeout=40, detalle='cinco rangos y pose sincronizados sin ruido')
            stamp = ranges[0][0]
            _, actual = min(node.robot_history, key=lambda p: abs(p[0]-stamp))
            comparison_scene = deepcopy(applied)
            comparison_scene['robot'].update(x=actual[0], y=actual[1], yaw_rad=actual[2])
            observation, info = env.reset(seed=42, options={'escenario': comparison_scene})
            actual_ranges = np.array([r[1] for r in ranges])
            expected_ranges = np.array(info['distancias_sin_ruido_m'])
            errors = np.abs(actual_ranges-expected_ranges)
            scan = scans[stamp]
            assert len(scan.ranges) == 360
            assert abs(scan.angle_increment-math.pi/180) < 1e-7
            assert float(np.max(errors)) < .03, f'Diferencia mayor a 3 cm: {errors}'
            assert np.max(np.abs(observation[5:] - np.array(states[-1][5:]))) < .01
            result = {'pose_mundo': list(actual), 'gazebo_m': actual_ranges.tolist(),
                      'gymnasium_m': expected_ranges.tolist(), 'error_m': errors.tolist(),
                      'estado_gazebo': states[-1], 'estado_gymnasium': observation.tolist(),
                      'error_max_m': float(np.max(errors))}
            results.append(result)
            print(json.dumps({'pose': episode, 'error_max_m': result['error_max_m']}), flush=True)
        report = {'fecha_utc': datetime.now(timezone.utc).isoformat(), 'ruido_desactivado': True,
                  'criterio_m': .03, 'comparaciones': results,
                  'error_max_m': max(r['error_max_m'] for r in results), 'aprobado': True}
        reporte.parent.mkdir(parents=True, exist_ok=True)
        reporte.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        print(json.dumps(report, indent=2), flush=True)
    finally:
        env.close()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
