"""Estado normalizado de 7 valores, con odometría alineada al mundo."""
import json
import math
import random
from collections import deque
from pathlib import Path

from ament_index_python.packages import get_package_share_directory, PackageNotFoundError
import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Range
from tf2_msgs.msg import TFMessage
from std_msgs.msg import Float64MultiArray, MultiArrayDimension, String


def envolver_pi(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def validar_escenario(data):
    if not isinstance(data, dict):
        raise ValueError('El escenario debe ser un objeto JSON')
    if data.get('estado', 'listo') != 'listo':
        raise ValueError('Episodio en transición o con error')
    meta, origen = data['meta'], data['odom_en_mundo']
    if not isinstance(meta, dict) or not isinstance(origen, dict):
        raise ValueError('Meta y odom_en_mundo deben ser objetos')
    inicio = data.get('publicar_desde_ns', 0)
    if isinstance(inicio, bool) or not isinstance(inicio, int) or inicio < 0:
        raise ValueError('publicar_desde_ns debe ser un entero no negativo')
    valores = [meta['x'], meta['y'], origen['x'], origen['y'], origen['yaw_rad']]
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           for v in valores):
        raise ValueError('Meta y transformación deben contener números finitos')
    if any(abs(meta[k]) > 1 for k in ('x', 'y')):
        raise ValueError('Meta fuera de la arena de 2 x 2 m')
    if not isinstance(origen.get('frame_id'), str) or not origen['frame_id']:
        raise ValueError('Falta frame_id en odom_en_mundo')
    return data


def pose_mundo(pose_odom, origen):
    x, y, yaw = pose_odom
    c, s = math.cos(origen['yaw_rad']), math.sin(origen['yaw_rad'])
    return (origen['x'] + c*x - s*y, origen['y'] + s*x + c*y,
            envolver_pi(origen['yaw_rad'] + yaw))


def construir_estado(rangos, pose, meta):
    if len(rangos) != 5 or not all(math.isfinite(v) and 0 <= v <= 2 for v in rangos):
        raise ValueError('Se necesitan cinco distancias válidas entre 0 y 2 m')
    x, y, yaw = pose
    if not all(math.isfinite(v) for v in (x, y, yaw, meta['x'], meta['y'])):
        raise ValueError('Pose o meta no finitas')
    dx, dy = meta['x'] - x, meta['y'] - y
    distance = math.hypot(dx, dy)
    # En la meta no hay dirección preferida.
    angle = envolver_pi(math.atan2(dy, dx) - yaw) if distance > 1e-9 else 0.0
    return [v / 2.0 for v in rangos] + [min(distance / 2.83, 1.0), angle / math.pi]


def stamp_ns(stamp):
    return stamp.sec * 1_000_000_000 + stamp.nanosec


def escenario_por_defecto():
    try:
        return str(Path(get_package_share_directory('kairo_control')) / 'config/escenario_inicial.json')
    except PackageNotFoundError:
        return str(Path(__file__).resolve().parents[1] / 'config/escenario_inicial.json')


class Estado(Node):
    def __init__(self):
        super().__init__('estado_kairo')
        self.declare_parameter('escenario', escenario_por_defecto())
        self.declare_parameter('max_edad', 1.0)
        self.declare_parameter('max_desfase', 0.3)
        self.declare_parameter('sigma_pos', 0.0)
        self.declare_parameter('sigma_yaw', 0.0)
        self.declare_parameter('seed', 42)
        self.declare_parameter('fuente_pose', 'ruedas')
        self.fuente_pose = self.get_parameter('fuente_pose').value
        if self.fuente_pose not in ('ruedas', 'mundo_idealizado'):
            raise ValueError('fuente_pose debe ser ruedas o mundo_idealizado')
        self.sigma_pos = float(self.get_parameter('sigma_pos').value)
        self.sigma_yaw = float(self.get_parameter('sigma_yaw').value)
        if not all(math.isfinite(v) and v >= 0 for v in (self.sigma_pos, self.sigma_yaw)):
            raise ValueError('El ruido de pose debe ser finito y no negativo')
        self.rng = random.Random(self.get_parameter('seed').value)
        self.path = Path(self.get_parameter('escenario').value)
        self.max_edad = float(self.get_parameter('max_edad').value)
        self.max_desfase = float(self.get_parameter('max_desfase').value)
        if not all(math.isfinite(v) and v > 0 for v in (self.max_edad, self.max_desfase)):
            raise ValueError('max_edad y max_desfase deben ser positivos y finitos')
        self.rangos = [None] * 5
        self.odom = None
        self.historial_odom = deque(maxlen=500)
        self.config = None
        self.contenido = None
        self.ultimo_tiempo = None
        self.ultimo_aviso = None
        self.publicado_scan = None
        self.pub = self.create_publisher(Float64MultiArray, '/estado_kairo', 10)
        self.diagnostico = self.create_publisher(String, '/kairo/estado_diagnostico', 10)
        for i in range(5):
            self.create_subscription(Range, f'/rango_{i}', self.callback_rango(i), 10)
        if self.fuente_pose == 'ruedas':
            self.create_subscription(Odometry, '/odom', self.recibir_odom, qos_profile_sensor_data)
        else:
            self.create_subscription(TFMessage, '/kairo/poses_mundo', self.recibir_mundo,
                                     qos_profile_sensor_data)
        self.recargar()
        self.create_timer(0.01, self.publicar)
        self.get_logger().info(f'Estado a 5 Hz; escenario: {self.path}')

    def aviso(self, text):
        if text != self.ultimo_aviso:
            self.get_logger().info(text)
            self.ultimo_aviso = text

    def limpiar(self):
        self.publicado_scan = None
        self.rangos = [None] * 5
        self.odom = None
        self.historial_odom.clear()

    def recargar(self):
        try:
            contenido = self.path.read_text(encoding='utf-8')
            if contenido != self.contenido:
                config = validar_escenario(json.loads(contenido))
                self.config, self.contenido = config, contenido
                self.rng = random.Random(self.get_parameter('seed').value)
                self.limpiar()
                self.aviso(f'Meta cargada: {config["meta"]}; origen odom: {config["odom_en_mundo"]}')
            return True
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.config = self.contenido = None
            self.limpiar()
            self.aviso(f'Esperando escenario válido: {exc}')
            return False

    def callback_rango(self, i):
        def recibir(msg):
            if (not math.isfinite(msg.range) or not 0 <= msg.range <= 2 or
                    msg.header.frame_id != f'kairo_rango_{i}'):
                self.rangos[i] = None
                return
            self.rangos[i] = (stamp_ns(msg.header.stamp), float(msg.range))
        return recibir

    def recibir_odom(self, msg):
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        vals = (p.x, p.y, q.x, q.y, q.z, q.w)
        if not all(math.isfinite(v) for v in vals):
            self.odom = None
            return
        norm = math.hypot(q.x, q.y, q.z, q.w)
        if norm < 1e-9:
            self.odom = None
            return
        qx, qy, qz, qw = (v / norm for v in (q.x, q.y, q.z, q.w))
        yaw = math.atan2(2 * (qw*qz + qx*qy), 1 - 2 * (qy*qy + qz*qz))
        self.odom = (stamp_ns(msg.header.stamp), (p.x, p.y, yaw), msg.header.frame_id)
        if self.historial_odom and self.odom[0] < self.historial_odom[-1][0]:
            self.historial_odom.clear()
        self.historial_odom.append(self.odom)

    def recibir_mundo(self, msg):
        # Ablación explícita: localización idealizada, sin modificar /odom ni la física.
        for transform in msg.transforms:
            if transform.header.frame_id != 'arena_2x2' or transform.child_frame_id != 'Kairo':
                continue
            odom = Odometry()
            odom.header = transform.header
            odom.pose.pose.position.x = transform.transform.translation.x
            odom.pose.pose.position.y = transform.transform.translation.y
            odom.pose.pose.orientation = transform.transform.rotation
            self.recibir_odom(odom)

    def localizar(self, pose):
        return (pose_mundo(pose, self.config['odom_en_mundo'])
                if self.fuente_pose == 'ruedas' else pose)

    def publicar(self):
        now = self.get_clock().now().nanoseconds
        if self.ultimo_tiempo is not None and now < self.ultimo_tiempo:
            self.limpiar()
            self.aviso('Reloj reiniciado; esperando entradas nuevas')
        self.ultimo_tiempo = now
        if not self.recargar():
            return
        if self.odom is None or any(r is None for r in self.rangos):
            self.aviso('Esperando cinco rangos y odometría')
            return
        stamps = [r[0] for r in self.rangos]
        if min(stamps) < self.config.get('publicar_desde_ns', 0):
            return
        if len(set(stamps)) != 1:
            return  # No mezclar sectores de dos escaneos distintos.
        if stamps[0] == self.publicado_scan:
            return
        marco = (self.config['odom_en_mundo']['frame_id']
                 if self.fuente_pose == 'ruedas' else 'arena_2x2')
        if self.odom[2] != marco:
            self.aviso('El marco de /odom no coincide con el escenario')
            return
        compatibles = [o for o in self.historial_odom if o[2] == self.odom[2]]
        if not compatibles:
            return
        odom = min(compatibles, key=lambda o: abs(o[0] - stamps[0]))
        if any(not -1e-6 <= (now - t)*1e-9 <= self.max_edad for t in (*stamps, odom[0])):
            self.aviso('Entradas antiguas o de un instante futuro; estado suspendido')
            return
        if abs(stamps[0] - odom[0])*1e-9 > self.max_desfase:
            self.aviso('Rangos y odometría demasiado separados en el tiempo')
            return
        pose = self.localizar(odom[1])
        pose = (pose[0] + self.rng.gauss(0, self.sigma_pos),
                pose[1] + self.rng.gauss(0, self.sigma_pos),
                envolver_pi(pose[2] + self.rng.gauss(0, self.sigma_yaw)))
        msg = Float64MultiArray()
        msg.layout.dim = [MultiArrayDimension(
            label='r0/2,r1/2,r2/2,r3/2,r4/2,d_meta/2.83,angulo_meta/pi', size=7, stride=7)]
        msg.data = construir_estado([r[1] for r in self.rangos], pose, self.config['meta'])
        self.pub.publish(msg)
        self.publicado_scan = stamps[0]
        self.diagnostico.publish(String(data=json.dumps({
            'estado': list(msg.data), 'scan_ns': stamps[0], 'odom_ns': odom[0],
            'publicacion_ns': now, 'ejecucion_id': self.config.get('ejecucion_id'),
            'fuente_pose': self.fuente_pose,
            'pose_observada': list(pose),
            'pose_odom_mundo': list(self.localizar(odom[1]))})))
        self.aviso('Publicando /estado_kairo: siete valores a 5 Hz')


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = Estado()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception:
        if rclpy.ok():
            raise
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
