"""Seis reinicios desde reposo o giros previos, sin navegación ni aprendizaje."""
import json
from pathlib import Path
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.qos import QoSProfile, ReliabilityPolicy
from std_msgs.msg import Bool, String
from tf2_msgs.msg import TFMessage
from kairo_control.estado import stamp_ns
from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios, guardar_json, yaw


def main():
    root = Path(sys.argv[1])
    rclpy.init()
    node = GestorEpisodios()
    registro_qos = QoSProfile(depth=1000, reliability=ReliabilityPolicy.BEST_EFFORT)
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

    node.create_subscription(TFMessage, '/kairo/poses_mundo', world, registro_qos)
    node.create_subscription(Odometry, '/odom', lambda msg: record('odom', {
        'ns': stamp_ns(msg.header.stamp), 'v': msg.twist.twist.linear.x,
        'w': msg.twist.twist.angular.z}), registro_qos)
    node.create_subscription(String, '/kairo/estado_diagnostico',
        lambda msg: record('estado', json.loads(msg.data)), 100)
    cases = [('reposo', 0., 0.), ('giro_izquierda', .05, 1.2), ('giro_derecha', .05, -1.2)]*2
    completed = []
    try:
        for index, (name, v, w) in enumerate(cases, 1):
            folder = root/f'ensayo_{index}'
            folder.mkdir()
            stream = (folder/'traza.jsonl').open('w', buffering=1)
            # Preacondicionamiento en el centro libre, lejos de obstáculos.
            scenario = crear_escenario(3033, 1)
            scenario['robot'].update(x=0., y=0., yaw_rad=0.)
            scenario['meta'].update(x=.7, y=.7)
            for obj, (x, y) in zip(scenario['obstaculos'],
                [(-.8, -.8), (-.8, 0.), (-.8, .8), (.8, -.8), (.8, 0.), (.8, .8)]):
                obj.update(x=x, y=y)
            scenario['verificacion'] = 'Diagnóstico manual: centro libre para giro previo'
            node.aplicar(scenario, root/'simulacion')
            start = node.sim_ns
            deadline = time.monotonic()+60
            while node.sim_ns-start < 1_500_000_000:
                if time.monotonic() > deadline:
                    raise RuntimeError('Tiempo agotado en preacondicionamiento')
                cmd = Twist()
                cmd.linear.x, cmd.angular.z = v, w
                node.cmd.publish(cmd)
                node.spin(.01)
                if max(abs(value) for value in node.poses['Kairo'][1][:2]) > .5:
                    raise RuntimeError('Preacondicionamiento fuera del centro libre')
            record('fin_preacondicionamiento', {'ns': node.sim_ns, 'v_orden': v, 'w_orden': w})
            # El gestor debe detener, recolocar y estabilizar sin ayuda del ensayo.
            applied = node.aplicar(crear_escenario(4070, 3), root/'simulacion')
            guardar_json(folder/'escenario.json', applied)
            node.esperar(lambda: node.sim_ns >= applied['inicio_sim_ns']+800_000_000,
                         timeout=20, detalle='sensores tras el reinicio')
            node.drenar(.15)
            stream.close()
            stream = None
            completed.append({'ensayo': index, 'condicion_previa': name,
                              'ejecucion_id': applied['ejecucion_id']})
            guardar_json(root/'progreso.json', {'ensayos': completed})
            print(json.dumps(completed[-1]), flush=True)
        guardar_json(root/'resumen.json', {'ensayos': completed, 'navegacion': False,
            'fuente_pose': 'mundo_idealizado', 'semilla': 4070, 'episodio': 3,
            'alcance': 'Reinicio y primeras observaciones; acciones calculadas fuera de línea, no ejecutadas.'})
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
