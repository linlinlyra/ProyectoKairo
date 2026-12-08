"""Tres repeticiones del escenario 4070/3 con trazas pasivas de control."""
import json
import math
from pathlib import Path
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, String
from tf2_msgs.msg import TFMessage
from rclpy.qos import qos_profile_sensor_data
from kairo_control.estado import stamp_ns
from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios, guardar_json, yaw


def main():
    root = Path(sys.argv[1])
    if (root/'resumen.json').exists():
        raise FileExistsError('No sobrescribir una reproducción terminada')
    rclpy.init()
    node = GestorEpisodios()
    stream = None

    def record(kind, data):
        if stream is not None:
            stream.write(json.dumps({'tipo': kind, **data})+'\n')

    def world(msg):
        for tf in msg.transforms:
            if tf.header.frame_id == 'arena_2x2' and tf.child_frame_id == 'Kairo':
                p = tf.transform.translation
                record('mundo', {'ns': stamp_ns(tf.header.stamp), 'x': p.x, 'y': p.y,
                                 'yaw': yaw(tf.transform.rotation)})

    def scan(msg):
        hits = []
        for i, distance in enumerate(msg.ranges):
            if math.isfinite(distance) and msg.range_min <= distance <= msg.range_max and distance > 0:
                angle = msg.angle_min+i*msg.angle_increment
                x, y = -.032+distance*math.cos(angle), distance*math.sin(angle)
                hits.append((math.hypot(x, y), math.atan2(y, x)))
        if hits:
            distance, bearing = min(hits)
            record('scan', {'ns': stamp_ns(msg.header.stamp), 'min_centro_m': distance,
                            'bearing_min_rad': bearing})

    node.create_subscription(TFMessage, '/kairo/poses_mundo', world, qos_profile_sensor_data)
    node.create_subscription(LaserScan, '/scan', scan, qos_profile_sensor_data)
    node.create_subscription(String, '/kairo/decision_diagnostico',
        lambda msg: record('accion', json.loads(msg.data)), 100)
    node.create_subscription(String, '/kairo/estado_diagnostico',
        lambda msg: record('estado', json.loads(msg.data)), 100)
    node.create_subscription(Twist, '/cmd_vel',
        lambda msg: record('cmd', {'ns': node.sim_ns, 'v': msg.linear.x, 'w': msg.angular.z}), 100)
    results = []
    try:
        for repetition in range(1, 4):
            folder = root/f'repeticion_{repetition}'
            folder.mkdir()
            stream = (folder/'traza.jsonl').open('w', buffering=1)
            applied = node.aplicar(crear_escenario(4070, 3), root/'simulacion')
            guardar_json(folder/'escenario.json', applied)
            uid = applied['ejecucion_id']
            path = root/'simulacion/evaluaciones/dqn'/uid/'resultado.json'
            heartbeat = [time.monotonic()]

            def finished():
                if time.monotonic()-heartbeat[0] >= 10:
                    print(json.dumps({'repeticion': repetition, 'reloj_ns': node.sim_ns}), flush=True)
                    heartbeat[0] = time.monotonic()
                return path.exists()

            node.esperar(finished, timeout=300, detalle=f'fin de repetición {repetition}')
            result = json.loads(path.read_text())
            if result.get('episodio_valido') is not True:
                raise RuntimeError('Repetición inválida; conservar para revisar infraestructura')
            stream.close()
            stream = None
            guardar_json(folder/'resultado.json', result)
            results.append({'repeticion': repetition, 'ejecucion_id': uid,
                            'resultado': result['resultado'], 'tiempo_s': result['tiempo_simulado_s']})
            guardar_json(root/'progreso.json', {'repeticiones': results})
            print(json.dumps(results[-1]), flush=True)
            node.esperar(node.quieto, timeout=30, detalle='detención entre repeticiones')
        guardar_json(root/'resumen.json', {'repeticiones': results, 'semilla': 4070, 'episodio': 3,
            'fuente_pose': 'mundo_idealizado', 'pesos_fijos': True, 'aprendizaje': False})
    finally:
        if stream is not None:
            stream.close()
        for _ in range(5):
            node.cmd.publish(Twist())
            node.enable.publish(Bool(data=False))
            node.drenar(.05)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
