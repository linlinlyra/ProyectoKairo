"""Coloca un episodio por servicios ROS 2 y guarda su referencia de odometría."""
import argparse
from collections import deque
from datetime import datetime, timezone
import fcntl
import json
import math
from pathlib import Path
import tempfile
import time
from uuid import uuid4

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.utilities import remove_ros_args
from ros_gz_interfaces.msg import Entity
from ros_gz_interfaces.srv import ControlWorld, SetEntityPose
from rosgraph_msgs.msg import Clock
from std_msgs.msg import Bool
from std_srvs.srv import Trigger
from tf2_msgs.msg import TFMessage

from .escenarios import crear_escenario
from .estado import envolver_pi, stamp_ns


def guardar_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                     prefix=path.name, suffix='.tmp', delete=False) as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')
        tmp = Path(stream.name)
    tmp.replace(path)


def yaw(q):
    norm = math.hypot(q.x, q.y, q.z, q.w)
    if not math.isfinite(norm) or norm < 1e-9:
        raise ValueError('Cuaternión inválido')
    x, y, z, w = (v / norm for v in (q.x, q.y, q.z, q.w))
    return math.atan2(2 * (w*z + x*y), 1 - 2 * (y*y + z*z))


def origen_odom(pose_world, pose_odom, frame_id='odom'):
    xw, yw, tw = pose_world
    xo, yo, to = pose_odom
    angle = envolver_pi(tw - to)
    c, s = math.cos(angle), math.sin(angle)
    return {'frame_id': frame_id, 'x': xw - c*xo + s*yo,
            'y': yw - s*xo - c*yo, 'yaw_rad': angle}


class GestorEpisodios(Node):
    def __init__(self, sensor_qos=None):
        super().__init__('gestor_episodios')
        sensor_qos = sensor_qos or qos_profile_sensor_data
        self.control = self.create_client(ControlWorld, '/world/arena_2x2/control')
        self.set_pose = self.create_client(SetEntityPose, '/world/arena_2x2/set_pose/blocking')
        self.reset_sensores = self.create_client(Trigger, '/kairo/reiniciar_sensores')
        self.cmd = self.create_publisher(Twist, '/cmd_vel', 10)
        self.enable = self.create_publisher(Bool, '/model/Kairo/enable', 10)
        self.bloqueado = False
        self.sim_ns = None
        self.poses = {}
        self.odom = deque(maxlen=500)
        self.robot_history = deque(maxlen=100)
        self.create_subscription(Clock, '/clock', self.clock_cb, sensor_qos)
        self.create_subscription(Odometry, '/odom', self.odom_cb, sensor_qos)
        self.create_subscription(TFMessage, '/kairo/poses_mundo', self.poses_cb, sensor_qos)

    def clock_cb(self, msg):
        self.sim_ns = stamp_ns(msg.clock)

    def odom_cb(self, msg):
        try:
            p = msg.pose.pose.position
            pose = (p.x, p.y, yaw(msg.pose.pose.orientation))
            v = msg.twist.twist
            if all(math.isfinite(x) for x in (*pose, v.linear.x, v.angular.z)):
                self.odom.append((stamp_ns(msg.header.stamp), pose, msg.header.frame_id,
                                  v.linear.x, v.angular.z))
        except ValueError:
            return

    def poses_cb(self, msg):
        for transform in msg.transforms:
            if transform.header.frame_id != 'arena_2x2':
                continue
            name = transform.child_frame_id
            p = transform.transform.translation
            try:
                pose = (p.x, p.y, yaw(transform.transform.rotation))
                if not all(math.isfinite(v) for v in pose):
                    continue
                item = (stamp_ns(transform.header.stamp), pose)
                self.poses[name] = item
                if name == 'Kairo':
                    self.robot_history.append(item)
            except ValueError:
                continue

    def spin(self, seconds=0.05):
        if self.bloqueado:
            self.cmd.publish(Twist())
            self.enable.publish(Bool(data=False))
        rclpy.spin_once(self, timeout_sec=seconds)

    def esperar(self, condition, timeout=20, detalle='condición'):
        deadline = time.monotonic() + timeout
        while rclpy.ok() and time.monotonic() < deadline:
            if condition():
                return
            self.spin()
        raise RuntimeError(f'Tiempo agotado esperando {detalle}')

    def drenar(self, seconds=0.3):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.spin()

    def llamar(self, client, request):
        future = client.call_async(request)
        self.esperar(future.done, timeout=10, detalle=client.srv_name)
        result = future.result()
        if result is None or not result.success:
            raise RuntimeError(f'Gazebo rechazó {client.srv_name}')
        return result

    def pausar(self, pause):
        req = ControlWorld.Request()
        req.world_control.pause = pause
        self.llamar(self.control, req)
        self.drenar()

    def colocar(self, name, x, y, z, angle=0.0):
        req = SetEntityPose.Request()
        req.entity.name, req.entity.type = name, Entity.MODEL
        req.pose.position.x, req.pose.position.y, req.pose.position.z = float(x), float(y), float(z)
        req.pose.orientation.z = math.sin(angle / 2)
        req.pose.orientation.w = math.cos(angle / 2)
        self.llamar(self.set_pose, req)

    def quieto(self):
        if not self.odom or len(self.robot_history) < 2:
            return False
        first, last = self.robot_history[0], self.robot_history[-1]
        # Medir estabilidad durante los últimos 0,3 s de tiempo simulado.
        samples = [p for p in self.robot_history if p[0] >= last[0] - 350_000_000]
        if not samples or last[0] - samples[0][0] < 250_000_000:
            return False
        first = samples[0]
        elapsed = (last[0] - first[0]) * 1e-9
        speed = math.hypot(last[1][0] - first[1][0], last[1][1] - first[1][1]) / elapsed
        turn = abs(envolver_pi(last[1][2] - first[1][2])) / elapsed
        return (speed < 0.005 and turn < 0.02 and
                abs(self.odom[-1][3]) < 0.005 and abs(self.odom[-1][4]) < 0.02)

    def coincide(self, data, desde):
        expected = [(o['nombre'], o['x'], o['y'], 0.0) for o in data['obstaculos']]
        r, g = data['robot'], data['meta']
        expected += [('Kairo', r['x'], r['y'], r['yaw_rad']), ('meta_visual', g['x'], g['y'], 0.0)]
        for name, x, y, angle in expected:
            item = self.poses.get(name)
            if item is None or item[0] <= desde:
                return False
            p = item[1]
            if math.hypot(p[0] - x, p[1] - y) > 0.015:
                return False
            if abs(envolver_pi(p[2] - angle)) > 0.03:
                return False
        return True

    def aplicar(self, data, salida):
        salida = Path(salida)
        actual = salida / 'escenario_actual.json'
        for client in (self.control, self.set_pose, self.reset_sensores):
            if not client.wait_for_service(timeout_sec=10):
                raise RuntimeError(f'Falta {client.srv_name}; iniciar bridge y sensores')
        self.drenar()
        # Evitar que una teleoperación o controlador siga enviando movimiento.
        publishers = self.get_publishers_info_by_topic('/cmd_vel')
        if len(publishers) > 1:
            others = [p for p in publishers if p.node_name != self.get_name()]
            names = {p.node_name for p in others}
            controllers={'agente_dqn':'dqn','agente_astar':'astar','controlador_difuso':'difuso'}
            if (others and len(names)==1 and names.issubset(controllers) and
                    len(publishers)-len(others) == 1):
                controller = controllers[next(iter(names))]
                pause_dqn = self.create_client(Trigger, f'/kairo/{controller}/pausar')
                try:
                    if not pause_dqn.wait_for_service(timeout_sec=5):
                        raise RuntimeError(f'El agente {controller} no ofrece su servicio de pausa')
                    self.llamar(pause_dqn, Trigger.Request())
                    self.esperar(lambda: self.count_publishers('/cmd_vel') <= 1,
                                 timeout=5, detalle='liberación de cmd_vel por DQN')
                finally:
                    self.destroy_client(pause_dqn)
            else:
                raise RuntimeError('Detén teleoperación/controladores antes de cambiar el episodio')
        guardar_json(actual, {'estado': 'reiniciando', 'semilla': data['semilla'], 'episodio': data['episodio']})
        self.bloqueado = True
        try:
            self.get_logger().info('Deteniendo Kairo y bloqueando el accionamiento')
            self.pausar(False)
            self.esperar(lambda: self.sim_ns is not None and self.odom and 'Kairo' in self.poses,
                         detalle='reloj, odometría y poses del mundo')
            self.robot_history.clear()
            self.esperar(self.quieto, detalle='robot detenido')
            self.pausar(True)
            desde = self.sim_ns
            for obj in data['obstaculos']:
                self.colocar(obj['nombre'], obj['x'], obj['y'], obj['z'])
            self.colocar('meta_visual', data['meta']['x'], data['meta']['y'], 0.012)
            robot = data['robot']
            self.colocar('Kairo', robot['x'], robot['y'], robot['z'], robot['yaw_rad'])
            self.robot_history.clear()
            self.pausar(False)
            self.esperar(lambda: self.coincide(data, desde) and self.quieto(), timeout=30,
                         detalle='entidades colocadas y robot estable')
            self.pausar(True)
            world_stamp, world_pose = self.poses['Kairo']
            odom = min(self.odom, key=lambda o: abs(o[0] - world_stamp))
            if abs(odom[0] - world_stamp) > 100_000_000 or odom[2] != 'odom':
                raise RuntimeError('No se pudo alinear la odometría con la pose del mundo')
            reset = self.llamar(self.reset_sensores, Trigger.Request())
            data.update({
                'estado': 'listo', 'aplicado_en_gazebo': True,
                'ejecucion_id': uuid4().hex,
                'fecha_utc': datetime.now(timezone.utc).isoformat(),
                'odom_en_mundo': origen_odom(world_pose, odom[1], odom[2]),
                'robot_medido': {'x': world_pose[0], 'y': world_pose[1], 'yaw_rad': world_pose[2]},
                'odom_al_inicio': {'x': odom[1][0], 'y': odom[1][1], 'yaw_rad': odom[1][2]},
                'velocidad_inicial': {'v_m_s': odom[3], 'w_rad_s': odom[4]},
                'inicio_sim_ns': self.sim_ns, 'publicar_desde_ns': self.sim_ns,
                'sensores': reset.message,
            })
            guardar_json(salida / f'episodio_{data["episodio"]:03d}_seed_{data["semilla"]}.json', data)
            guardar_json(actual, data)
            self.bloqueado = False
            self.cmd.publish(Twist())
            for _ in range(5):
                self.enable.publish(Bool(data=True))
                self.drenar(0.05)
            self.pausar(False)
            self.get_logger().info(f'Episodio listo: {actual}')
            return data
        except BaseException as exc:
            guardar_json(actual, {'estado': 'error', 'detalle': str(exc),
                                  'semilla': data['semilla'], 'episodio': data['episodio']})
            self.bloqueado = True
            try:
                self.pausar(True)
            except Exception:
                pass
            raise


def main(args=None):
    import sys
    parser = argparse.ArgumentParser(description='Aplicar un episodio reproducible a Kairo en Gazebo Jetty')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--episodio', type=int, default=1)
    parser.add_argument('--salida', type=Path, default=Path.cwd() / 'resultados/wsl')
    parser.add_argument('--dry-run', action='store_true')
    opts = parser.parse_args(remove_ros_args(args=args if args is not None else sys.argv)[1:])
    if opts.episodio < 0:
        parser.error('--episodio debe ser >= 0')
    data = crear_escenario(opts.seed, opts.episodio)
    if opts.dry_run:
        print(json.dumps(data, indent=2))
        return
    opts.salida.mkdir(parents=True, exist_ok=True)
    # Un solo escritor por directorio, incluso al invocar dos CLI simultáneos.
    with (opts.salida / '.gestor.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error('Otro gestor está trabajando en este directorio')
        rclpy.init(args=args)
        node = None
        try:
            node = GestorEpisodios()
            result = node.aplicar(data, opts.salida)
            print(json.dumps({'semilla': result['semilla'], 'episodio': result['episodio'],
                              'robot_medido': result['robot_medido'], 'meta': result['meta'],
                              'inicio_sim_ns': result['inicio_sim_ns']}, indent=2))
        except (RuntimeError, OSError, ValueError) as exc:
            print(f'ERROR: {exc}', file=sys.stderr)
            raise SystemExit(1)
        finally:
            if node is not None:
                node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()


if __name__ == '__main__':
    main()
