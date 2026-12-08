"""Dos secuencias de las cinco acciones, sin detenerse entre segmentos."""
from collections import deque
import csv
import json
from pathlib import Path
import sys
import time
import rclpy
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool
from kairo_control.escenarios import crear_escenario
from kairo_control.estado import pose_mundo, envolver_pi
from kairo_control.gestor_episodios import GestorEpisodios, guardar_json

ACTIONS = [(0.15, 0.), (0.15, .5), (.05, 1.2), (.15, -.5), (.05, -1.2)]


def main():
    root = Path(sys.argv[1])
    if (root/'resumen.json').exists():
        raise FileExistsError('No sobrescribir ensayos existentes')
    rclpy.init()
    node = GestorEpisodios()
    node.robot_history = deque(maxlen=1000)
    node.odom = deque(maxlen=1000)
    results = []
    protocol = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else None
    cases = protocol['ensayos'] if protocol else [
        {'nombre': f'secuencia_{i}', 'segmentos': [{'duracion_s': .8, 'v': ACTIONS[a][0], 'w': ACTIONS[a][1], 'accion': a} for a in order]}
        for i, order in enumerate(([0, 2, 4, 1, 3], [0, 4, 2, 3, 1]), 1)]
    try:
        for index, case in enumerate(cases, 1):
            folder = root/case['nombre']
            if folder.exists():
                raise FileExistsError('No sobrescribir una secuencia existente')
            segments = case['segmentos']
            if not segments or any(s['duracion_s'] <= 0 or abs(s['v']) > .15 or abs(s['w']) > 1.2 for s in segments):
                raise ValueError('Segmentos inválidos')
            limits = []
            for s in segments:
                limits.append((limits[-1] if limits else 0)+round(s['duracion_s']*1e9))
            total_ns = limits[-1]
            scenario = crear_escenario(3033, index)
            scenario['robot'].update(x=0., y=0., yaw_rad=0.)
            scenario['meta'].update(x=.7, y=.7)
            for obj, (x, y) in zip(scenario['obstaculos'],
                    [(-.8,-.8),(-.8,0.),(-.8,.8),(.8,-.8),(.8,0.),(.8,.8)]):
                obj.update(x=x, y=y)
            scenario['verificacion'] = 'Escenario diagnóstico manual: centro libre'
            manifest = node.aplicar(scenario, folder)
            node.robot_history.clear()
            node.odom.clear()
            start = node.sim_ns
            commands, segment = [], -1
            deadline = time.monotonic()+120
            while node.sim_ns-start < total_ns:
                if time.monotonic() > deadline:
                    raise RuntimeError('Reloj detenido')
                current = next(i for i, limit in enumerate(limits) if node.sim_ns-start < limit)
                s = segments[current]
                v, w = float(s['v']), float(s['w'])
                msg = Twist()
                msg.linear.x, msg.angular.z = v, w
                node.cmd.publish(msg)
                if current != segment:
                    commands.append({'tiempo_s': (node.sim_ns-start)*1e-9,
                        'stamp_ns': node.sim_ns, 'accion': s.get('accion', -1), 'v': v, 'w': w})
                    segment = current
                node.spin(.01)
                if max(abs(x) for x in node.poses['Kairo'][1][:2]) > .6:
                    raise RuntimeError('Fuera de la zona de ensayo')
            end = node.sim_ns
            node.cmd.publish(Twist())
            node.enable.publish(Bool(data=False))
            node.drenar(1.)
            rows = []
            for timestamp, actual in sorted(node.robot_history):
                if not start <= timestamp <= end or not node.odom:
                    continue
                odom = min(node.odom, key=lambda o: abs(o[0]-timestamp))
                if abs(odom[0]-timestamp) > 30_000_000:
                    continue
                aligned = pose_mundo(odom[1], manifest['odom_en_mundo'])
                rows.append({'tiempo_s': (timestamp-start)*1e-9, 'stamp_mundo_ns': timestamp,
                    'stamp_odom_ns': odom[0], 'real_x': actual[0], 'real_y': actual[1],
                    'real_yaw': actual[2], 'odom_x': aligned[0], 'odom_y': aligned[1],
                    'odom_yaw': aligned[2], 'error_pos_m': ((actual[0]-aligned[0])**2+(actual[1]-aligned[1])**2)**.5,
                    'error_yaw_rad': envolver_pi(actual[2]-aligned[2])})
            guardar_json(folder/'ordenes.json', commands)
            if rows:
                with (folder/'muestras.csv').open('w', newline='') as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
            if len(rows) < 30 or rows[-1]['tiempo_s'] < total_ns*1e-9-.15 or len(commands) != len(segments):
                guardar_json(folder/'registro_incompleto.json', {'muestras': len(rows), 'ordenes': len(commands),
                    'ultimo_tiempo_s': rows[-1]['tiempo_s'] if rows else None})
                raise RuntimeError('Registro incompleto de transición')
            result = {'secuencia': index, 'nombre': case['nombre'], 'acciones': [s.get('accion', -1) for s in segments], 'muestras': len(rows),
                      'ejecucion_id': manifest['ejecucion_id'], 'ultimo_tiempo_s': rows[-1]['tiempo_s']}
            results.append(result)
            guardar_json(root/'resumen.json', results)
            print(json.dumps(result), flush=True)
    finally:
        node.cmd.publish(Twist())
        for _ in range(5):
            node.enable.publish(Bool(data=False))
            node.drenar(.05)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
