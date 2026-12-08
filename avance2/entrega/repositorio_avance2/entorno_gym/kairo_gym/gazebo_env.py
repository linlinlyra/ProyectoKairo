"""Gymnasium sobre ROS/Gazebo pausado. Importar solo con el entorno ROS cargado."""
import math
from pathlib import Path
import random
import time

import gymnasium as gym
import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from rclpy.qos import QoSProfile, ReliabilityPolicy
from ros_gz_interfaces.srv import ControlWorld
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool

from kairo_control.emulador_sensores import extraer_distancias
from kairo_control.estado import construir_estado, pose_mundo, stamp_ns, envolver_pi
from kairo_control.gestor_episodios import GestorEpisodios, guardar_json
from kairo_control.monitor_episodios import minimo_centro
from .env import ACTIONS, KairoEnv, validate_scenario
from .escenarios import crear_escenario


def transition_reward(before, after, nearest, distances, steps):
    collision, reached = nearest < .13, after < .15
    terminated = bool(collision or reached)
    truncated = bool(steps >= 300 and not terminated)
    outcome = 'colision' if collision else 'meta' if reached else 'tiempo_agotado' if truncated else None
    parts = {'terminal': -150. if collision else 100. if reached else 0.,
             'paso': -.05, 'progreso': 20*(before-after),
             'cercania_frontal': -.2 if min(distances[1:4]) < .2 else 0.}
    return float(sum(parts.values())), terminated, truncated, outcome, parts


class GazeboKairoEnv(gym.Env):
    """El controlador ve scan/odom; pose real solo para recompensa y evaluación.

    Requiere una sesión exclusiva: monitor:=false, dqn:=false, física de 1 ms.
    Cada acción avanza 200 iteraciones; el mundo queda pausado entre acciones.
    Los errores de infraestructura se propagan y no se etiquetan como timeout.
    """
    metadata = {'render_modes': []}

    def __init__(self, output, sigma_dist=.01, sigma_pos=.005, sigma_yaw=.01):
        super().__init__()
        template = KairoEnv(sigma_dist=sigma_dist, sigma_pos=sigma_pos, sigma_yaw=sigma_yaw)
        self.action_space, self.observation_space = template.action_space, template.observation_space
        self.noise = (float(sigma_dist), float(sigma_pos), float(sigma_yaw))
        self.owns_context = not rclpy.ok()
        if self.owns_context:
            rclpy.init()
        # Los pasos de física producen ráfagas de mensajes. Mantener historial
        # suficiente para alinear scan, odometría y poses después del avance.
        sensor_qos = QoSProfile(depth=1000, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.node = GestorEpisodios(sensor_qos=sensor_qos)
        self.node.create_subscription(LaserScan, '/scan', self._scan_cb, sensor_qos)
        self.output = Path(output)
        self.scan = None
        self.manifest = None
        self.steps, self.episode = 0, 0
        self.finished, self.closed = True, False
        self.length, self.last_point, self.last_pose_stamp = 0., None, -1

    def _scan_cb(self, msg):
        if msg.header.frame_id == 'base_scan' and extraer_distancias(msg) is not None:
            self.scan = msg

    def _sample(self, previous_stamp=-1):
        if self.scan is None or self.node.sim_ns is None:
            return None
        timestamp = stamp_ns(self.scan.header.stamp)
        if timestamp <= previous_stamp or timestamp < self.manifest['publicar_desde_ns']:
            return None
        if not -1_000_000 <= self.node.sim_ns-timestamp <= 220_000_000:
            return None
        if not self.node.odom or not self.node.robot_history:
            return None
        odom = min(self.node.odom, key=lambda o: abs(o[0]-timestamp))
        actual = min(self.node.robot_history, key=lambda p: abs(p[0]-timestamp))
        if abs(odom[0]-timestamp) > 50_000_000 or abs(actual[0]-timestamp) > 60_000_000:
            return None
        if odom[2] != self.manifest['odom_en_mundo']['frame_id']:
            return None
        nearest = minimo_centro(self.scan)
        if nearest is None:
            return None
        return timestamp, odom, actual, nearest, extraer_distancias(self.scan)

    def _advance(self):
        start = self.node.sim_ns
        request = ControlWorld.Request()
        request.world_control.pause = True
        request.world_control.multi_step = 200
        self.node.llamar(self.node.control, request)
        self.node.esperar(lambda: self.node.sim_ns >= start+199_000_000, timeout=30, detalle='avance de 200 iteraciones')
        self.node.drenar(.05)
        elapsed = self.node.sim_ns-start
        if abs(elapsed-200_000_000) > 2_000_000:
            raise RuntimeError(f'El paso simulado no fue de 0.2 s: {elapsed*1e-9}')
        return elapsed

    def _wait_sample(self, previous=-1, detail='observación alineada'):
        try:
            self.node.esperar(lambda: self._sample(previous) is not None, timeout=20, detalle=detail)
        except Exception as exc:
            guardar_json(self.output/f'alineacion_{time.time_ns()}.json', {
                'error': str(exc), 'sim_ns': self.node.sim_ns, 'scan_anterior_ns': previous,
                'scan_recibido_ns': stamp_ns(self.scan.header.stamp) if self.scan is not None else None,
                'frame_scan': self.scan.header.frame_id if self.scan is not None else None,
                'odom_ultimos_ns': [o[0] for o in list(self.node.odom)[-10:]],
                'poses_ultimas_ns': [p[0] for p in list(self.node.robot_history)[-10:]],
                'ejecucion_id': self.manifest['ejecucion_id']})
            raise
        return self._sample(previous)

    def _observation(self, sample):
        timestamp, odom, actual, nearest, clean = sample
        distances = [max(0., min(2., v+self.rng.gauss(0., self.noise[0]))) for v in clean]
        pose = pose_mundo(odom[1], self.manifest['odom_en_mundo'])
        observed = (pose[0]+self.rng.gauss(0., self.noise[1]),
                    pose[1]+self.rng.gauss(0., self.noise[1]),
                    envolver_pi(pose[2]+self.rng.gauss(0., self.noise[2])))
        obs = np.asarray(construir_estado(distances, observed, self.manifest['meta']), dtype=np.float32)
        goal = self.manifest['meta']
        distance = math.hypot(goal['x']-actual[1][0], goal['y']-actual[1][1])
        self.sample_stamp = timestamp
        self.distance = distance
        info = {'ejecucion_id': self.manifest['ejecucion_id'], 'scan_ns': timestamp,
                'edad_scan_s': (self.node.sim_ns-timestamp)*1e-9,
                'pose_real': list(actual[1]), 'pose_odom_mundo': list(pose),
                'distancia_meta_m': distance, 'min_centro_m': nearest[0],
                'distancias_m': distances, 'pasos': self.steps,
                'tiempo_simulado_s': self.steps*.2, 'longitud_trayectoria_m': self.length,
                'resultado': None, 'exito': False, 'colision': False,
                'fuente_observacion': 'scan y odometría; sin pose real en la entrada de la red'}
        return obs, info

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        options = options or {}
        if set(options)-{'escenario', 'semilla_escenario', 'episodio'}:
            raise ValueError('Opciones de reset desconocidas')
        if 'escenario' in options and (set(options)-{'escenario'}):
            raise ValueError('Usar escenario o semilla/episodio, no ambos')
        self.episode = int(options.get('episodio', self.episode+1))
        scenario_seed = int(options.get('semilla_escenario', seed if seed is not None else 4040))
        scenario = options.get('escenario')
        if scenario is None:
            scenario = crear_escenario(scenario_seed, self.episode)
        scenario = validate_scenario(scenario)
        self.finished = True
        self.scan = None
        self.manifest = self.node.aplicar(scenario, self.output)
        self.node.pausar(True)
        self.rng = random.Random(seed if seed is not None else scenario_seed+self.episode)
        self.steps, self.length = 0, 0.
        self.last_point, self.last_pose_stamp = None, -1
        # Asegurar adquisición posterior al reset sin mover el robot.
        self._advance()
        sample = self._wait_sample(detail='scan, odometría y pose real tras reset')
        observation, info = self._observation(sample)
        self.last_point, self.last_pose_stamp = sample[2][1], sample[2][0]
        self.finished = False
        return observation, info

    def step(self, action):
        if self.manifest is None or self.finished or self.closed:
            raise RuntimeError('Llamar reset antes de step y tras terminar')
        if isinstance(action, (bool, np.bool_)) or not self.action_space.contains(action):
            raise ValueError('Acción entera entre 0 y 4')
        before = self.distance
        previous = self.sample_stamp
        command = Twist()
        command.linear.x, command.angular.z = map(float, ACTIONS[int(action)])
        try:
            self.node.cmd.publish(command)
            # Entregar la orden al bridge mientras el mundo sigue pausado.
            self.node.drenar(.04)
            elapsed = self._advance()
            sample = self._wait_sample(previous, detail='observación nueva después de la acción')
            self.steps += 1
            for stamp, pose in sorted(self.node.robot_history):
                if self.last_pose_stamp < stamp <= sample[2][0]:
                    self.length += math.hypot(pose[0]-self.last_point[0], pose[1]-self.last_point[1])
                    self.last_point, self.last_pose_stamp = pose, stamp
            observation, info = self._observation(sample)
            reward, terminated, truncated, outcome, parts = transition_reward(
                before, self.distance, info['min_centro_m'], info['distancias_m'], self.steps)
            self.finished = terminated or truncated
            info.update(resultado=outcome, exito=outcome == 'meta', colision=outcome == 'colision',
                        recompensa_componentes=parts, avance_fisica_s=elapsed*1e-9)
            if self.finished:
                self.node.cmd.publish(Twist())
                self.node.enable.publish(Bool(data=False))
                self.node.drenar(.04)
            return observation, reward, terminated, truncated, info
        except Exception as exc:
            guardar_json(self.output/f'infraestructura_{time.time_ns()}.json', {
                'error': str(exc), 'sim_ns': self.node.sim_ns,
                'scan_anterior_ns': previous,
                'scan_recibido_ns': stamp_ns(self.scan.header.stamp) if self.scan is not None else None,
                'odom_ultimos_ns': [o[0] for o in list(self.node.odom)[-10:]],
                'poses_ultimas_ns': [p[0] for p in list(self.node.robot_history)[-10:]],
                'ejecucion_id': self.manifest['ejecucion_id'], 'pasos_confirmados': self.steps})
            self.finished = True
            self.node.cmd.publish(Twist())
            self.node.enable.publish(Bool(data=False))
            self.node.drenar(.05)
            raise

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.node.cmd.publish(Twist())
        for _ in range(5):
            self.node.enable.publish(Bool(data=False))
            self.node.drenar(.03)
        self.node.destroy_node()
        if self.owns_context and rclpy.ok():
            rclpy.shutdown()
