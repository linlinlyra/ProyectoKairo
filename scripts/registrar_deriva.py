"""Mide ruedas frente al mundo durante la ablación, sin controlar el robot."""
import json
import math
from pathlib import Path
import sys
from collections import deque

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from nav_msgs.msg import Odometry
from tf2_msgs.msg import TFMessage
from std_msgs.msg import String
from kairo_control.estado import pose_mundo, envolver_pi
from kairo_control.gestor_episodios import GestorEpisodios


def main():
    root = Path(sys.argv[1])
    rclpy.init()
    node = Node('registro_deriva_kairo')
    node.odom = deque(maxlen=500)
    node.robot_history = deque(maxlen=500)
    node.poses = {}
    node.create_subscription(Odometry, '/odom',
        lambda msg: GestorEpisodios.odom_cb(node, msg), qos_profile_sensor_data)
    node.create_subscription(TFMessage, '/kairo/poses_mundo',
        lambda msg: GestorEpisodios.poses_cb(node, msg), qos_profile_sensor_data)
    stream = (root/'deriva.jsonl').open('a', buffering=1)

    def record(msg):
        try:
            data = json.loads(msg.data)
            scene = json.loads((root/'simulacion/escenario_actual.json').read_text())
            if scene.get('ejecucion_id') != data.get('ejecucion_id') or not node.odom or not node.robot_history:
                return
            stamp = data['scan_ns']
            odom = min(node.odom, key=lambda o: abs(o[0]-stamp))
            world = min(node.robot_history, key=lambda o: abs(o[0]-stamp))
            if max(abs(odom[0]-stamp), abs(world[0]-stamp)) > 60_000_000:
                return
            estimated = pose_mundo(odom[1], scene['odom_en_mundo'])
            real = world[1]
            stream.write(json.dumps({'ejecucion_id': data['ejecucion_id'],
                'scan_ns': stamp, 'fuente_pose': data['fuente_pose'],
                'error_pos_m': math.hypot(estimated[0]-real[0], estimated[1]-real[1]),
                'error_yaw_rad': abs(envolver_pi(estimated[2]-real[2])),
                'edad_estado_s': (data['publicacion_ns']-stamp)*1e-9,
                'desfase_pose_s': abs(data['odom_ns']-stamp)*1e-9})+'\n')
        except (OSError, ValueError, KeyError):
            return

    node.create_subscription(String, '/kairo/estado_diagnostico', record, 50)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        stream.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
