"""Cinco sectores del LiDAR como Range, con reloj de simulación a 5 Hz."""
import math
import random

import rclpy
from geometry_msgs.msg import TransformStamped
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan, Range
from tf2_ros.static_transform_broadcaster import StaticTransformBroadcaster
from std_srvs.srv import Trigger

ANGULOS = (70.0, 35.0, 0.0, -35.0, -70.0)
ANCHO = math.radians(15.0)
ALCANCE = 2.0


def extraer_distancias(scan):
    if not scan.ranges or not math.isfinite(scan.angle_increment) or scan.angle_increment == 0:
        return None
    if not math.isfinite(scan.angle_min):
        return None
    salida = []
    for centro in ANGULOS:
        valores = []
        for i, distancia in enumerate(scan.ranges):
            delta = scan.angle_min + i * scan.angle_increment - math.radians(centro)
            if abs(math.atan2(math.sin(delta), math.cos(delta))) > ANCHO / 2 + 1e-9:
                continue
            # +inf representa ausencia de retorno; NaN y valores fuera de
            # rango no se convierten en espacio libre.
            if distancia == math.inf:
                valores.append(ALCANCE)
            elif math.isfinite(distancia) and scan.range_min <= distancia <= scan.range_max:
                valores.append(min(ALCANCE, max(0.0, distancia)))
        if not valores:
            return None
        salida.append(min(valores))
    return salida


class EmuladorSensores(Node):
    def __init__(self):
        super().__init__('emulador_sensores')
        self.declare_parameter('sigma', 0.0)
        self.declare_parameter('seed', 42)
        self.declare_parameter('max_edad_scan', 1.0)
        self.sigma = float(self.get_parameter('sigma').value)
        self.max_edad = float(self.get_parameter('max_edad_scan').value)
        if not math.isfinite(self.sigma) or self.sigma < 0:
            raise ValueError('sigma debe ser finito y no negativo')
        if not math.isfinite(self.max_edad) or self.max_edad <= 0:
            raise ValueError('max_edad_scan debe ser positivo y finito')
        self.rng = random.Random(self.get_parameter('seed').value)
        self.scan = None
        self.min_stamp_ns = 0
        self.parent_frame = None
        self.tf = StaticTransformBroadcaster(self)
        self.pubs = [self.create_publisher(Range, f'/rango_{i}', 10) for i in range(5)]
        self.create_subscription(LaserScan, '/scan', self.recibir, qos_profile_sensor_data)
        self.create_service(Trigger, '/kairo/reiniciar_sensores', self.reiniciar)
        self.get_logger().info('Cinco Range a 5 Hz; ángulos: +70, +35, 0, -35, -70 grados')

    def recibir(self, scan):
        if scan.header.stamp.sec * 1_000_000_000 + scan.header.stamp.nanosec < self.min_stamp_ns:
            return
        valores = extraer_distancias(scan)
        if valores is None or not scan.header.frame_id:
            self.scan = None
            return
        if scan.header.frame_id != self.parent_frame:
            transforms = []
            for i, angulo in enumerate(ANGULOS):
                transform = TransformStamped()
                transform.header = scan.header
                transform.child_frame_id = f'kairo_rango_{i}'
                transform.transform.rotation.z = math.sin(math.radians(angulo) / 2)
                transform.transform.rotation.w = math.cos(math.radians(angulo) / 2)
                transforms.append(transform)
            self.tf.sendTransform(transforms)
            self.parent_frame = scan.header.frame_id
        self.scan = (scan.header.stamp, valores)
        self.publicar()

    def reiniciar(self, request, response):
        self.scan = None
        self.min_stamp_ns = self.get_clock().now().nanoseconds
        seed = self.get_parameter('seed').value
        self.rng = random.Random(seed)
        response.success = True
        response.message = f'Sensores reiniciados; seed={seed}'
        return response

    def publicar(self):
        if self.scan is None:
            return
        stamp, valores = self.scan
        edad = self.get_clock().now().nanoseconds * 1e-9 - (stamp.sec + stamp.nanosec * 1e-9)
        if edad < -1e-6 or edad > self.max_edad:
            self.scan = None
            return
        for i, (pub, distancia) in enumerate(zip(self.pubs, valores)):
            msg = Range()
            msg.header.stamp = stamp
            msg.header.frame_id = f'kairo_rango_{i}'
            msg.radiation_type = Range.ULTRASOUND
            msg.field_of_view = ANCHO
            msg.min_range = 0.0
            msg.max_range = ALCANCE
            msg.range = max(0.0, min(ALCANCE, distancia + self.rng.gauss(0, self.sigma)))
            pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = EmuladorSensores()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception:
        # Lyrical puede invalidar el contexto desde el manejador de SIGINT
        # antes de que spin termine. Con contexto activo, propagar el error.
        if rclpy.ok():
            raise
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
