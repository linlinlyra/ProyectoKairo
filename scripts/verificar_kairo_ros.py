"""Prueba breve de sensores y movimiento; ejecutar con simulador y bridge activos."""
import json
import math
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan


def main():
    rclpy.init()
    node = rclpy.create_node('verificar_kairo_ros')
    data = {'scan': 0, 'odom': 0, 'clock': 0}
    poses = []

    def scan(msg):
        data['scan'] += 1
        data['rayos'] = len(msg.ranges)
        data['rayos_finitos'] = sum(math.isfinite(x) for x in msg.ranges)

    def odom(msg):
        data['odom'] += 1
        p = msg.pose.pose.position
        poses.append((p.x, p.y))

    def clock(msg):
        data['clock'] += 1
        data['tiempo_simulado'] = msg.clock.sec + msg.clock.nanosec * 1e-9

    node.create_subscription(LaserScan, '/scan', scan, qos_profile_sensor_data)
    node.create_subscription(Odometry, '/odom', odom, qos_profile_sensor_data)
    node.create_subscription(Clock, '/clock', clock, qos_profile_sensor_data)
    pub = node.create_publisher(Twist, '/cmd_vel', 10)
    try:
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and not all(data[k] for k in ('scan', 'odom', 'clock')):
            rclpy.spin_once(node, timeout_sec=0.1)
        if not all(data[k] for k in ('scan', 'odom', 'clock')):
            raise RuntimeError('Faltan sensores: ' + json.dumps(data))
        start = poses[-1]
        start_sim = data['tiempo_simulado']
        deadline = time.monotonic() + 10
        command = Twist()
        command.linear.x = 0.05
        while time.monotonic() < deadline and data['tiempo_simulado'] - start_sim < 2:
            pub.publish(command)
            rclpy.spin_once(node, timeout_sec=0.05)
        end = poses[-1]
        data['desplazamiento_odom_m'] = math.hypot(end[0] - start[0], end[1] - start[1])
        data['movimiento_confirmado'] = data['desplazamiento_odom_m'] > 0.01
        print(json.dumps(data, indent=2), flush=True)
        if not data['movimiento_confirmado']:
            raise RuntimeError('No se confirmo movimiento mayor a 1 cm')
    finally:
        for _ in range(10):
            pub.publish(Twist())
            rclpy.spin_once(node, timeout_sec=0.05)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
