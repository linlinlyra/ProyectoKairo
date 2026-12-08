"""Evalúa episodios en tiempo simulado y conserva métricas por ejecución."""
from collections import deque
import csv
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import time

import rclpy
from nav_msgs.msg import Odometry
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.signals import SignalHandlerOptions
from rosgraph_msgs.msg import Clock as ClockMsg
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, String, Float64
from tf2_msgs.msg import TFMessage

from .estado import stamp_ns, validar_escenario
from .gestor_episodios import guardar_json, yaw

DT_NS = 200_000_000
MAX_PASOS = 300
META_M = 0.15
COLISION_M = 0.13


def filtrar_retornos_aislados(scan):
    values=list(scan.ranges)
    if len(values)<3:return values
    output=values.copy()
    for i,value in enumerate(values):
        before,after=values[(i-1)%len(values)],values[(i+1)%len(values)]
        if (all(math.isfinite(x) and scan.range_min<=x<=scan.range_max for x in (value,before,after))
                and 0<value<.25 and before>value+.08 and after>value+.08):
            output[i]=min(before,after)
    return output


def minimo_centro(scan, x_lidar=-0.032, y_lidar=0.0, yaw_lidar=0.0, filtrar_aislados=False):
    """Distancia de los extremos de todos los rayos válidos al centro."""
    if (not scan.ranges or not math.isfinite(scan.angle_increment) or
            scan.angle_increment == 0 or not math.isfinite(scan.angle_min)):
        return None
    coverage = abs(scan.angle_increment) * (len(scan.ranges) - 1)
    if coverage < 2 * math.pi - 2 * abs(scan.angle_increment):
        return None
    distances, raw = [], []
    values=filtrar_retornos_aislados(scan) if filtrar_aislados else scan.ranges
    for i, value in enumerate(values):
        if not math.isfinite(value) or not scan.range_min <= value <= scan.range_max or value <= 0:
            continue
        angle = scan.angle_min + i * scan.angle_increment + yaw_lidar
        distances.append(math.hypot(x_lidar + value * math.cos(angle),
                                    y_lidar + value * math.sin(angle)))
        raw.append(scan.ranges[i])
    return (min(distances), min(raw)) if distances else None


def condicion_final(distancia_meta, distancia_obstaculo, pasos):
    # Prioridad explícita si coinciden dos condiciones en el mismo ciclo.
    if distancia_obstaculo < COLISION_M:
        return 'colision'
    if distancia_meta < META_M:
        return 'meta'
    return 'tiempo_agotado' if pasos >= MAX_PASOS else None


def guardar_csv(path, rows, columns):
    with tempfile.NamedTemporaryFile(mode='w', newline='', encoding='utf-8',
                                     dir=path.parent, suffix='.tmp', delete=False) as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
        tmp = Path(stream.name)
    tmp.replace(path)


class MonitorEpisodios(Node):
    def __init__(self):
        super().__init__('monitor_episodios')
        self.declare_parameter('salida', str(Path.cwd() / 'resultados/wsl'))
        self.declare_parameter('escenario', '')
        self.declare_parameter('metodo', 'manual')
        self.declare_parameter('max_edad', 1.0)
        self.declare_parameter('gracia_inicial', 2.0)
        self.declare_parameter('lidar_x', -0.032)
        self.declare_parameter('lidar_y', 0.0)
        self.declare_parameter('lidar_yaw', 0.0)
        self.declare_parameter('filtrar_aislados',False)
        self.filter_isolated=bool(self.get_parameter('filtrar_aislados').value)
        self.salida = Path(self.get_parameter('salida').value)
        self.salida.mkdir(parents=True, exist_ok=True)
        self.path = Path(self.get_parameter('escenario').value or self.salida / 'escenario_actual.json')
        self.max_edad = float(self.get_parameter('max_edad').value)
        self.gracia = float(self.get_parameter('gracia_inicial').value)
        self.lidar = tuple(float(self.get_parameter(k).value) for k in ('lidar_x', 'lidar_y', 'lidar_yaw'))
        if not all(math.isfinite(v) and v > 0 for v in (self.max_edad, self.gracia)):
            raise ValueError('max_edad y gracia_inicial deben ser positivos y finitos')
        if not all(math.isfinite(v) for v in self.lidar):
            raise ValueError('Transformación del LiDAR inválida')
        self.lock = (self.salida / '.monitor.lock').open('a')
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock.close()
            raise RuntimeError('Ya existe un monitor para este directorio')
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.activo_pub = self.create_publisher(Bool, '/kairo/episodio_activo', latched)
        self.resultado_pub = self.create_publisher(String, '/kairo/resultado_episodio', latched)
        self.enable_pub = self.create_publisher(Bool, '/model/Kairo/enable', 10)
        self.activo_pub.publish(Bool(data=False))
        self.create_subscription(ClockMsg, '/clock', self.clock_cb, qos_profile_sensor_data)
        self.create_subscription(LaserScan, '/scan', self.scan_cb, qos_profile_sensor_data)
        self.create_subscription(Odometry, '/odom', self.odom_cb, qos_profile_sensor_data)
        self.create_subscription(TFMessage, '/kairo/poses_mundo', self.world_cb, qos_profile_sensor_data)
        self.create_subscription(Float64, '/kairo/tiempo_decision_ms', self.latency_cb, 10)
        self.sim_ns = self.previous_sim = None
        # Un manifiesto persistido puede pertenecer a otra sesión de Gazebo.
        # El contrato es iniciar el monitor antes de aplicar un episodio nuevo.
        try:
            self.signature = hashlib.sha256(self.path.read_bytes()).hexdigest()
        except OSError:
            self.signature = None
        self.config = None
        self.done = set()
        self.scan = None
        self.odom = deque(maxlen=500)
        self.world = deque(maxlen=500)
        self.start_ns = None
        self.last_sample_ns = None
        self.last_step = -1
        self.trajectory, self.decisions = [], []
        self.length = 0.0
        self.last_point = None
        self.stop_until = 0.0
        self.metodo = 'manual'
        self.last_error = None
        self.last_clock_eval = None
        self.latencies = []
        # El timer de pared permite detectar cambios de archivo aun con Gazebo
        # pausado. Los pasos y duraciones usan exclusivamente /clock.
        self.timer = self.create_timer(0.05, self.tick, clock=Clock(clock_type=ClockType.STEADY_TIME))
        self.get_logger().info(f'Monitor listo; esperando episodios en {self.path}')

    def clock_cb(self, msg):
        self.sim_ns = stamp_ns(msg.clock)
        if self.config is not None and (self.last_clock_eval is None or
                self.sim_ns < self.last_clock_eval or self.sim_ns - self.last_clock_eval >= 20_000_000):
            self.last_clock_eval = self.sim_ns
            self.evaluar()

    def latency_cb(self, msg):
        if self.config is not None and self.start_ns is not None and math.isfinite(msg.data) and msg.data >= 0:
            self.latencies.append(msg.data)

    def scan_cb(self, msg):
        if msg.header.frame_id != 'base_scan':
            self.scan = None
            return
        result = minimo_centro(msg, *self.lidar,filtrar_aislados=self.filter_isolated)
        self.scan = (stamp_ns(msg.header.stamp), *result) if result else None

    def odom_cb(self, msg):
        try:
            p = msg.pose.pose.position
            pose = (p.x, p.y, yaw(msg.pose.pose.orientation))
            if not all(math.isfinite(v) for v in pose):
                return
        except ValueError:
            return
        stamp = stamp_ns(msg.header.stamp)
        self.odom.append((stamp, pose, msg.header.frame_id))
        if self.config is None or self.start_ns is None or stamp < self.start_ns:
            return
        if msg.header.frame_id != self.config['odom_en_mundo']['frame_id']:
            return
        if stamp > self.start_ns + MAX_PASOS * DT_NS:
            return
        # La odometría es entrada del controlador, no verdad de evaluación.

    def world_cb(self, msg):
        for transform in msg.transforms:
            if transform.child_frame_id != 'Kairo' or transform.header.frame_id != 'arena_2x2':
                continue
            p = transform.transform.translation
            try:
                pose = (p.x, p.y, yaw(transform.transform.rotation))
            except ValueError:
                continue
            if not all(math.isfinite(v) for v in pose):
                continue
            stamp = stamp_ns(transform.header.stamp)
            self.world.append((stamp, pose))
            if (self.config is not None and self.start_ns is not None and
                    self.start_ns <= stamp <= self.start_ns + MAX_PASOS * DT_NS):
                self.registrar_pose(stamp, pose)

    def registrar_pose(self, stamp, pose):
        world = pose
        if self.trajectory and stamp <= self.trajectory[-1]['stamp_sim_ns']:
            return
        if self.last_point is not None:
            self.length += math.hypot(world[0] - self.last_point[0], world[1] - self.last_point[1])
        self.last_point = world
        self.trajectory.append({'stamp_sim_ns': stamp, 'tiempo_s': (stamp - self.start_ns)*1e-9,
                                'x_m': world[0], 'y_m': world[1], 'yaw_rad': world[2]})

    def recargar(self):
        try:
            content = self.path.read_bytes()
            signature = hashlib.sha256(content).hexdigest()
            if signature == self.signature:
                return
            data = json.loads(content)
            transition = isinstance(data, dict) and data.get('estado') in ('reiniciando', 'error')
            if self.config is not None:
                self.finalizar('interrumpido_por_reinicio' if transition else 'escenario_modificado', detener=False)
            self.stop_until = 0.0
            self.signature = signature
            if transition:
                return
            validar_escenario(data)
            if data.get('aplicado_en_gazebo') is not True:
                raise ValueError('Escenario no aplicado por el gestor')
            uid = data.get('ejecucion_id', '')
            if not isinstance(uid, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', uid):
                raise ValueError('Falta ejecucion_id; aplicar un nuevo episodio con el gestor actualizado')
            if type(data.get('inicio_sim_ns')) is not int or data['inicio_sim_ns'] < 0:
                raise ValueError('Falta inicio_sim_ns válido')
            if type(data.get('semilla')) is not int or type(data.get('episodio')) is not int or data['episodio'] < 0:
                raise ValueError('Semilla y episodio deben ser enteros válidos')
            metodo = self.get_parameter('metodo').value
            if not isinstance(metodo, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', metodo):
                raise ValueError('metodo solo admite letras, números, guion y guion bajo')
            target = self.salida / 'evaluaciones' / metodo / uid / 'resultado.json'
            if uid in self.done or target.exists():
                return
            self.config, self.metodo = data, metodo
            self.start_ns = None
            self.last_sample_ns = None
            self.scan = None
            self.odom.clear()
            self.world.clear()
            self.trajectory, self.decisions = [], []
            self.latencies = []
            self.length, self.last_point, self.last_step = 0.0, None, -1
            self.get_logger().info(f'Preparando evaluación: seed={data["semilla"]}, episodio={data["episodio"]}, método={metodo}')
            self.last_error = None
        except (OSError, ValueError, KeyError, TypeError) as exc:
            if self.config is not None:
                self.finalizar('escenario_invalido')
            if str(exc) != self.last_error:
                self.get_logger().info(f'Esperando escenario válido: {exc}')
                self.last_error = str(exc)
            # Reintentar incluso si el archivo inválido no cambia.
            self.signature = None

    def muestra(self):
        if self.scan is None or not self.odom or self.sim_ns is None:
            return None
        stamp = self.scan[0]
        floor = self.config.get('publicar_desde_ns', self.config['inicio_sim_ns'])
        if stamp < floor or not 0 <= self.sim_ns - stamp <= self.max_edad*1e9:
            return None
        candidates = [o for o in self.odom if floor <= o[0] <= self.sim_ns and
                      self.sim_ns - o[0] <= self.max_edad*1e9 and
                      o[2] == self.config['odom_en_mundo']['frame_id']]
        if not candidates:
            return None
        odom = min(candidates, key=lambda o: abs(o[0] - stamp))
        if abs(odom[0] - stamp) > 100_000_000:
            return None
        actual = [p for p in self.world if floor <= p[0] <= self.sim_ns]
        if not actual:
            return None
        actual = min(actual, key=lambda p: abs(p[0]-stamp))
        if abs(actual[0]-stamp) > 100_000_000:
            return None
        world = actual[1]
        goal = self.config['meta']
        distance = math.hypot(goal['x'] - world[0], goal['y'] - world[1])
        return distance, self.scan[1], self.scan[2], stamp, world

    def tick(self):
        self.recargar()
        if time.monotonic() < self.stop_until:
            self.enable_pub.publish(Bool(data=False))
        self.evaluar()

    def evaluar(self):
        if self.config is None or self.sim_ns is None:
            return
        if self.previous_sim is not None and self.sim_ns < self.previous_sim:
            self.finalizar('reloj_reiniciado')
            self.previous_sim = self.sim_ns
            return
        self.previous_sim = self.sim_ns
        if self.sim_ns < self.config['inicio_sim_ns']:
            return
        sample = self.muestra()
        if sample is not None:
            self.last_sample_ns = self.sim_ns
        if self.start_ns is None:
            if sample is None:
                if self.sim_ns - self.config['inicio_sim_ns'] > self.gracia*1e9:
                    self.finalizar('datos_no_disponibles')
                return
            self.start_ns = self.sim_ns
            self.registrar_pose(self.start_ns, sample[4])
            self.activo_pub.publish(Bool(data=True))
            self.get_logger().info('Episodio activo: 300 pasos de 0,2 s desde sensores disponibles')
        elapsed = max(0, self.sim_ns - self.start_ns)
        step = min(MAX_PASOS, elapsed // DT_NS)
        if sample is None:
            # No interpretar sensores ausentes como espacio libre o timeout válido.
            if (self.last_sample_ns is not None and
                    self.sim_ns-self.last_sample_ns > self.max_edad*1e9):
                self.finalizar('datos_no_disponibles')
            return
        if step <= self.last_step:
            return
        distance, nearest, raw, stamp, world = sample
        self.last_step = step
        self.decisions.append({'paso': step, 'tiempo_s': elapsed*1e-9, 'stamp_scan_ns': stamp,
                               'distancia_meta_m': distance, 'min_centro_m': nearest,
                               'min_scan_m': raw, 'edad_scan_s': (self.sim_ns-stamp)*1e-9})
        reason = condicion_final(distance, nearest, step)
        if reason:
            self.finalizar(reason)

    def finalizar(self, reason, detener=True):
        if self.config is None:
            return
        data = self.config
        self.config = None
        self.done.add(data['ejecucion_id'])
        self.activo_pub.publish(Bool(data=False))
        if detener:
            self.enable_pub.publish(Bool(data=False))
            self.stop_until = time.monotonic() + 0.5
        now = self.sim_ns if self.sim_ns is not None else data['inicio_sim_ns']
        if reason == 'reloj_reiniciado' and self.previous_sim is not None:
            now = max(now, self.previous_sim)
        start = self.start_ns if self.start_ns is not None else now
        elapsed = max(0, now - start) * 1e-9
        valid = reason in ('meta', 'colision', 'tiempo_agotado')
        path = self.salida / 'evaluaciones' / self.metodo / data['ejecucion_id']
        path.mkdir(parents=True, exist_ok=True)
        last = self.decisions[-1] if self.decisions else {}
        result = {
            'fuente_pose_evaluacion': 'Gazebo PosePublisher: Kairo en arena_2x2',
            'filtro_retornos_aislados':getattr(self,'filter_isolated',False),
            'semilla': data['semilla'], 'episodio': data['episodio'],
            'ejecucion_id': data['ejecucion_id'], 'metodo': self.metodo,
            'resultado': reason, 'episodio_valido': valid,
            'exito': reason == 'meta', 'colision': reason == 'colision',
            'pasos': min(MAX_PASOS, max(0, int(elapsed / 0.2 + 1e-8))),
            'tiempo_simulado_s': min(elapsed, 60.0) if valid else elapsed,
            'tiempo_deteccion_s': elapsed,
            'longitud_trayectoria_m': self.length,
            'distancia_meta_m': last.get('distancia_meta_m'),
            'min_centro_m': last.get('min_centro_m'), 'min_scan_m': last.get('min_scan_m'),
            'edad_scan_s': last.get('edad_scan_s'), 'muestras_evaluadas': len(self.decisions),
            'pasos_sin_registro': max(0, min(MAX_PASOS, int(elapsed/0.2 + 1e-8)) + 1 - len(self.decisions)),
            'inicio_preparacion_sim_ns': data['inicio_sim_ns'],
            'inicio_evaluacion_sim_ns': self.start_ns,
            'fecha_utc': datetime.now(timezone.utc).isoformat(),
            'parada_solicitada': detener,
            'criterio_colision': 'minimo de extremos de /scan completo respecto al centro < 0.13 m; no sensor de contacto',
            'fuente_trayectoria': '/kairo/poses_mundo: Kairo en arena_2x2',
            'decisiones_con_tiempo': len(self.latencies),
            'tiempo_decision_medio_ms': sum(self.latencies)/len(self.latencies) if self.latencies else None,
            'tiempo_decision_max_ms': max(self.latencies) if self.latencies else None,
            'configuracion': data,
        }
        guardar_csv(path / 'trayectoria.csv', self.trajectory,
                    ['stamp_sim_ns', 'tiempo_s', 'x_m', 'y_m', 'yaw_rad'])
        guardar_csv(path / 'decisiones.csv', self.decisions,
                    ['paso', 'tiempo_s', 'stamp_scan_ns', 'distancia_meta_m', 'min_centro_m', 'min_scan_m', 'edad_scan_s'])
        guardar_json(path / 'resultado.json', result)
        self.resultado_pub.publish(String(data=json.dumps(result, allow_nan=False)))
        self.get_logger().info(f'FIN: {reason}; resultado: {path / "resultado.json"}')

    def cerrar(self):
        self.timer.cancel()
        if self.config is not None:
            self.finalizar('monitor_interrumpido')
            for _ in range(10):
                self.enable_pub.publish(Bool(data=False))
                time.sleep(0.02)
        self.lock.close()


def main(args=None):
    # Mantener el contexto válido para detener y guardar al recibir Ctrl+C.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = None
    try:
        node = MonitorEpisodios()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception:
        if rclpy.ok():
            raise
    finally:
        if node is not None:
            if rclpy.ok():
                node.cerrar()
            else:
                node.lock.close()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
