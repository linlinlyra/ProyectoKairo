"""Ensayos abiertos en zona libre: órdenes frente a odometría y pose real."""
import csv
import json
import math
from pathlib import Path
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool
from kairo_control.escenarios import crear_escenario
from kairo_control.estado import pose_mundo, envolver_pi
from kairo_control.gestor_episodios import GestorEpisodios, guardar_json


def main():
    root = Path(sys.argv[1])
    root.mkdir(parents=True, exist_ok=True)
    if (root/'resumen.json').exists():
        raise FileExistsError('El directorio ya contiene ensayos; usar un directorio nuevo')
    rclpy.init()
    node = GestorEpisodios()
    cases = [('recto_x', 0., .15, 0., 3.), ('recto_y', math.pi/2, .15, 0., 3.),
             ('giro_izquierda', 0., 0., 1.2, 2.), ('giro_derecha', 0., 0., -1.2, 2.),
             ('arco_izquierda', 0., .15, .5, 3.), ('arco_derecha', 0., .15, -.5, 3.)]
    if '--cerrados' in sys.argv[2:]:
        cases = [('cerrado_izquierda', 0., .05, 1.2, 3.),
                 ('cerrado_derecha', 0., .05, -1.2, 3.)]
    if '--invertir' in sys.argv[2:]:
        cases.reverse()
    if '--solo-derecha' in sys.argv[2:]:
        cases = [case for case in cases if case[0] == 'cerrado_derecha']
    reports = []
    try:
        for index, (name, heading, v, w, duration) in enumerate(cases, 1):
            scenario = crear_escenario(3032, index)
            scenario['robot'].update(x=0., y=0., yaw_rad=heading)
            scenario['meta'].update(x=.7, y=.7)
            for obstacle, point in zip(scenario['obstaculos'],
                    [(-.8,-.8),(-.8,0.),(-.8,.8),(.8,-.8),(.8,0.),(.8,.8)]):
                obstacle.update(x=point[0], y=point[1])
            scenario['verificacion'] = 'Escenario diagnóstico manual: zona central libre'
            manifest = node.aplicar(scenario, root/name)
            node.robot_history.clear()
            node.odom.clear()
            start = node.sim_ns
            command = Twist()
            command.linear.x, command.angular.z = v, w
            samples, seen = [], set()
            deadline = time.monotonic()+90
            while node.sim_ns-start < duration*1e9:
                if time.monotonic() > deadline:
                    raise RuntimeError('El reloj simulado no avanzó en el plazo previsto')
                node.cmd.publish(command)
                node.spin(.01)
                if 'Kairo' in node.poses and max(abs(x) for x in node.poses['Kairo'][1][:2]) > .6:
                    raise RuntimeError('Movimiento fuera de la zona diagnóstica libre')
            end = node.sim_ns
            node.cmd.publish(Twist())
            node.enable.publish(Bool(data=False))
            # Esperar mensajes ya adquiridos antes de emparejar. Los buffers
            # cubren los tres segundos completos; no incluir muestras de parada.
            node.drenar(.6)
            for timestamp, actual in list(node.robot_history):
                if not start <= timestamp <= end or timestamp in seen or not node.odom:
                    continue
                odom = min(node.odom, key=lambda o: abs(o[0]-timestamp))
                if abs(odom[0]-timestamp) > 30_000_000:
                    continue
                aligned = pose_mundo(odom[1], manifest['odom_en_mundo'])
                samples.append({'tiempo_s': (timestamp-start)*1e-9,
                    'stamp_mundo_ns': timestamp, 'stamp_odom_ns': odom[0],
                    'real_x': actual[0], 'real_y': actual[1], 'real_yaw': actual[2],
                    'odom_x': aligned[0], 'odom_y': aligned[1], 'odom_yaw': aligned[2],
                    'odom_v': odom[3], 'odom_w': odom[4],
                    'error_pos_m': math.hypot(actual[0]-aligned[0], actual[1]-aligned[1]),
                    'error_yaw_rad': envolver_pi(actual[2]-aligned[2])})
                seen.add(timestamp)
            samples.sort(key=lambda s: s['stamp_mundo_ns'])
            if not samples:
                raise RuntimeError(f'Sin muestras en {name}')
            with (root/name/'muestras.csv').open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(samples[0]))
                writer.writeheader()
                writer.writerows(samples)
            if len(samples) < 20 or samples[-1]['tiempo_s'] < duration-.15:
                guardar_json(root/name/'registro_incompleto.json', {'muestras': len(samples), 'ultimo_tiempo_s': samples[-1]['tiempo_s']})
                raise RuntimeError(f'Muestras insuficientes en {name}')
            # Pendiente por mínimos cuadrados desde 0,5 s: excluye arranque.
            steady = [s for s in samples if s['tiempo_s'] >= .5]
            def slope(key, angular=False):
                values = [steady[0][key]]
                for previous, current in zip(steady, steady[1:]):
                    delta = current[key]-previous[key]
                    values.append(values[-1]+(envolver_pi(delta) if angular else delta))
                times = [s['tiempo_s'] for s in steady]
                mt, mv = sum(times)/len(times), sum(values)/len(values)
                return sum((t-mt)*(a-mv) for t,a in zip(times,values))/sum((t-mt)**2 for t in times)
            final = samples[-1]
            report = {'ensayo': name, 'v_orden_m_s': v, 'w_orden_rad_s': w,
                'duracion_orden_s': (end-start)*1e-9,
                'muestras': len(samples), 'error_pos_final_m': final['error_pos_m'],
                'error_yaw_final_rad': final['error_yaw_rad'],
                'real_v_proyectada_m_s': slope('real_x')*math.cos(heading)+slope('real_y')*math.sin(heading),
                'real_rapidez_trayectoria_m_s': sum(math.hypot(b['real_x']-a['real_x'], b['real_y']-a['real_y'])
                    for a,b in zip(steady, steady[1:]))/(steady[-1]['tiempo_s']-steady[0]['tiempo_s']),
                'real_w_rad_s': slope('real_yaw', True),
                'odom_w_rad_s': slope('odom_yaw', True),
                'odom_v_media_m_s': sum(s['odom_v'] for s in steady)/len(steady)}
            reports.append(report)
            guardar_json(root/'resumen.json', reports)
            print(json.dumps(report), flush=True)
    finally:
        node.cmd.publish(Twist())
        for _ in range(5):
            node.enable.publish(Bool(data=False))
            node.drenar(.05)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
