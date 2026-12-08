"""Registro bruto independiente: sellos de origen y recepción, sin controlar el robot."""
import json
import math
from pathlib import Path
import sys

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage


def stamp(s):
    return s.sec*1_000_000_000+s.nanosec


def pose(p, q):
    return [p.x, p.y, math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))]


class Recorder(Node):
    def __init__(self, path):
        super().__init__('registro_transferencia')
        self.declare_parameter('use_sim_time', True) if not self.has_parameter('use_sim_time') else None
        path.parent.mkdir(parents=True, exist_ok=True)
        self.stream = path.open('x', buffering=1)
        self.create_subscription(String, '/kairo/estado_diagnostico', lambda m: self.write('estado', json.loads(m.data)), 100)
        self.create_subscription(String, '/kairo/decision_diagnostico', lambda m: self.write('decision', json.loads(m.data)), 100)
        self.create_subscription(LaserScan, '/scan', self.scan, qos_profile_sensor_data)
        self.create_subscription(Odometry, '/odom', self.odom, qos_profile_sensor_data)
        self.create_subscription(TFMessage, '/kairo/poses_mundo', self.world, qos_profile_sensor_data)

    def write(self, kind, data):
        self.stream.write(json.dumps({'tipo': kind, 'recepcion_ns': self.get_clock().now().nanoseconds,
                                      **data}, allow_nan=False)+'\n')

    def scan(self, m):
        self.write('scan', {'stamp_ns': stamp(m.header.stamp), 'angulo_min': m.angle_min,
                   'incremento': m.angle_increment,
                   'rangos': [float(x) if math.isfinite(x) else None for x in m.ranges]})

    def odom(self, m):
        self.write('odom', {'stamp_ns': stamp(m.header.stamp),
                   'pose': pose(m.pose.pose.position, m.pose.pose.orientation),
                   'v': m.twist.twist.linear.x, 'w': m.twist.twist.angular.z})

    def world(self, m):
        for t in m.transforms:
            self.write('mundo', {'stamp_ns': stamp(t.header.stamp), 'modelo': t.child_frame_id,
                       'pose': pose(t.transform.translation, t.transform.rotation)})


def main():
    path = Path(sys.argv[1])
    rclpy.init(args=sys.argv[2:])
    node = Recorder(path)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stream.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
