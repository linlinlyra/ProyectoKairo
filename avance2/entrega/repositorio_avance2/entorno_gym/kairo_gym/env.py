"""Navegación 2D sin ROS ni Gazebo, con interfaz Gymnasium."""
from copy import deepcopy
import math

import gymnasium as gym
from gymnasium import spaces
import numpy as np

from .escenarios import crear_escenario

DT = 0.2
MAX_STEPS = 300
SENSOR_LIMIT = 2.0
LIDAR_MIN = 0.01
LIDAR_MAX = 3.5
LIDAR_X = -0.032
OBSTACLE_RADIUS = 0.075
COLLISION_DISTANCE = 0.13
GOAL_DISTANCE = 0.15
SECTOR_CENTERS = np.array([70., 35., 0., -35., -70.])
SCAN_ANGLES = np.deg2rad(np.arange(360, dtype=np.float64))
SECTOR_INDICES = tuple(np.flatnonzero(np.abs(np.arctan2(
    np.sin(SCAN_ANGLES - math.radians(a)),
    np.cos(SCAN_ANGLES - math.radians(a)))) <= math.radians(7.5) + 1e-12)
    for a in SECTOR_CENTERS)
ACTIONS = np.array([(0.15, 0.), (0.15, 0.5), (0.05, 1.2),
                    (0.15, -0.5), (0.05, -1.2)], dtype=np.float64)
ACTIONS.flags.writeable = False


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def integrate(pose, v, omega, dt=DT):
    x, y, theta = pose
    end = theta + omega * dt
    if abs(omega) < 1e-12:
        x += v * dt * math.cos(theta)
        y += v * dt * math.sin(theta)
    else:
        x += v / omega * (math.sin(end) - math.sin(theta))
        y -= v / omega * (math.cos(end) - math.cos(theta))
    return np.array([x, y, wrap(end)], dtype=np.float64)


def validate_scenario(scenario):
    if not isinstance(scenario, dict):
        raise ValueError('El escenario debe ser un diccionario')
    data = deepcopy(scenario)
    try:
        robot, goal, obstacles = data['robot'], data['meta'], data['obstaculos']
        if not 5 <= len(obstacles) <= 8:
            raise ValueError('Se necesitan entre 5 y 8 cilindros')
        values = [robot['x'], robot['y'], robot['yaw_rad'], goal['x'], goal['y']]
        values += [o[k] for o in obstacles for k in ('x', 'y')]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
            raise ValueError('Las coordenadas deben ser números finitos')
        if any(abs(v) > 1 for v in (robot['x'], robot['y'], goal['x'], goal['y'])):
            raise ValueError('Robot o meta fuera de la arena')
        if any(abs(o[k]) + OBSTACLE_RADIUS > 1 for o in obstacles for k in ('x', 'y')):
            raise ValueError('Cilindro fuera de la arena')
        centers = np.array([(o['x'], o['y']) for o in obstacles])
        start = np.array([robot['x'], robot['y']])
        clearance = min(1 - abs(start[0]), 1 - abs(start[1]),
                        float(np.min(np.linalg.norm(centers-start, axis=1) - OBSTACLE_RADIUS)))
        if clearance < COLLISION_DISTANCE:
            raise ValueError('El robot empieza dentro del umbral de colisión')
        for i, center in enumerate(centers):
            if i and np.any(np.linalg.norm(centers[:i] - center, axis=1) < 2 * OBSTACLE_RADIUS):
                raise ValueError('Hay cilindros solapados')
        return data
    except (KeyError, TypeError) as exc:
        raise ValueError(f'Escenario incompleto: {exc}') from exc


class KairoEnv(gym.Env):
    metadata = {'render_modes': ['rgb_array'], 'render_fps': 5}

    def __init__(self, render_mode=None, sigma_dist=0.01, sigma_pos=0.005, sigma_yaw=0.01):
        if render_mode not in (None, 'rgb_array'):
            raise ValueError('render_mode debe ser None o rgb_array')
        self.render_mode = render_mode
        self.sigma_dist, self.sigma_pos, self.sigma_yaw = map(float, (sigma_dist, sigma_pos, sigma_yaw))
        if not all(math.isfinite(v) and v >= 0 for v in (self.sigma_dist, self.sigma_pos, self.sigma_yaw)):
            raise ValueError('Las desviaciones de ruido deben ser finitas y no negativas')
        self.action_space = spaces.Discrete(5)
        self.observation_space = spaces.Box(
            low=np.array([0.]*6 + [-1.], dtype=np.float32),
            high=np.ones(7, dtype=np.float32), dtype=np.float32)
        self.pose = None
        self.scenario = None
        self.steps = 0
        self.finished = False
        self.length = 0.0

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        options = options or {}
        if set(options) - {'escenario', 'semilla_escenario', 'episodio'}:
            raise ValueError('Opciones válidas: escenario, semilla_escenario y episodio')
        if 'escenario' in options:
            if 'semilla_escenario' in options or 'episodio' in options:
                raise ValueError('Usar escenario o semilla/episodio, no ambos')
            scenario = options['escenario']
        else:
            scenario_seed = options.get('semilla_escenario', seed)
            if scenario_seed is None:
                scenario_seed = int(self.np_random.integers(0, 2**31))
            episode = options.get('episodio', 1)
            if (type(scenario_seed) is not int or type(episode) is not int or episode < 0):
                raise ValueError('Semilla y episodio deben ser enteros; episodio >= 0')
            scenario = crear_escenario(scenario_seed, episode)
        self.scenario = validate_scenario(scenario)
        robot, goal = self.scenario['robot'], self.scenario['meta']
        self.pose = np.array([robot['x'], robot['y'], wrap(robot['yaw_rad'])], dtype=np.float64)
        self.goal = np.array([goal['x'], goal['y']], dtype=np.float64)
        self.centers = np.array([(o['x'], o['y']) for o in self.scenario['obstaculos']], dtype=np.float64)
        self.steps, self.length, self.finished = 0, 0.0, False
        self._sense()
        obs = self._observation()
        info = self._info()
        info['escenario'] = deepcopy(self.scenario)
        return obs, info

    def _raycast(self):
        x, y, theta = self.pose
        origin = np.array([x + LIDAR_X*math.cos(theta), y + LIDAR_X*math.sin(theta)])
        angles = theta + SCAN_ANGLES
        directions = np.column_stack((np.cos(angles), np.sin(angles)))
        bounds = np.where(directions >= 0, 1., -1.)
        walls = np.full_like(directions, np.inf)
        np.divide(bounds - origin, directions, out=walls, where=np.abs(directions) > 1e-12)
        walls[walls < 0] = np.inf
        wall_hits = np.min(walls, axis=1)
        relative = origin - self.centers
        b = directions @ relative.T
        c = np.sum(relative**2, axis=1) - OBSTACLE_RADIUS**2
        disc = b*b - c
        root = np.sqrt(np.maximum(disc, 0.))
        entry, exit_ = -b-root, -b+root
        hits = np.where(entry >= 0, entry, exit_)
        hits[(disc < 0) | (hits < 0)] = np.inf
        ranges = np.minimum(wall_hits, np.min(hits, axis=1))
        return np.clip(ranges, LIDAR_MIN, LIDAR_MAX)

    def _sense(self):
        self.scan = self._raycast()
        self.clean_distances = np.array([min(SENSOR_LIMIT, float(np.min(self.scan[idx])))
                                         for idx in SECTOR_INDICES])
        self.distances = np.clip(self.clean_distances + self.np_random.normal(0, self.sigma_dist, 5), 0, SENSOR_LIMIT)
        endpoints_x = LIDAR_X + self.scan*np.cos(SCAN_ANGLES)
        endpoints_y = self.scan*np.sin(SCAN_ANGLES)
        self.nearest_center = float(np.min(np.hypot(endpoints_x, endpoints_y)))

    def _observation(self):
        measured = self.pose.copy()
        measured[:2] += self.np_random.normal(0, self.sigma_pos, 2)
        measured[2] = wrap(measured[2] + self.np_random.normal(0, self.sigma_yaw))
        self.measured_pose = measured
        delta = self.goal - measured[:2]
        distance = float(np.linalg.norm(delta))
        angle = wrap(math.atan2(delta[1], delta[0]) - measured[2]) if distance > 1e-9 else 0.0
        return np.array([*(self.distances / 2), min(distance / 2.83, 1.), angle / math.pi], dtype=np.float32)

    def _info(self, outcome=None, reward_parts=None):
        return {
            'semilla': self.scenario.get('semilla'), 'episodio': self.scenario.get('episodio'),
            'pose_real': self.pose.tolist(), 'pose_observada': self.measured_pose.tolist(),
            'distancias_m': self.distances.tolist(), 'distancias_sin_ruido_m': self.clean_distances.tolist(),
            'distancia_meta_m': float(np.linalg.norm(self.goal-self.pose[:2])),
            'min_centro_m': self.nearest_center, 'pasos': self.steps,
            'tiempo_simulado_s': self.steps * DT, 'longitud_trayectoria_m': self.length,
            'resultado': outcome, 'exito': outcome == 'meta', 'colision': outcome == 'colision',
            'recompensa_componentes': reward_parts or {},
        }

    def step(self, action):
        if self.pose is None or self.finished:
            raise RuntimeError('Llamar reset() antes de step() y después de terminar')
        if isinstance(action, (bool, np.bool_)) or not self.action_space.contains(action):
            raise ValueError('La acción debe ser un entero entre 0 y 4')
        before = float(np.linalg.norm(self.goal-self.pose[:2]))
        v, omega = ACTIONS[int(action)]
        self.pose = integrate(self.pose, float(v), float(omega))
        self.steps += 1
        self.length += float(v) * DT
        self._sense()
        obs = self._observation()
        distance = float(np.linalg.norm(self.goal-self.pose[:2]))
        collision = self.nearest_center < COLLISION_DISTANCE
        reached = distance < GOAL_DISTANCE
        terminated = bool(collision or reached)
        truncated = bool(self.steps >= MAX_STEPS and not terminated)
        outcome = 'colision' if collision else 'meta' if reached else 'tiempo_agotado' if truncated else None
        parts = {'terminal': -150. if collision else 100. if reached else 0.,
                 'paso': -0.05, 'progreso': 20 * (before-distance),
                 'cercania_frontal': -0.2 if min(self.distances[1:4]) < 0.20 else 0.}
        self.finished = terminated or truncated
        return obs, float(sum(parts.values())), terminated, truncated, self._info(outcome, parts)

    def render(self):
        if self.render_mode is None:
            return None
        if self.pose is None:
            raise RuntimeError('Llamar reset() antes de render()')
        size = 512
        coords = np.linspace(-1.1, 1.1, size)
        xx, yy = np.meshgrid(coords, coords[::-1])
        image = np.full((size, size, 3), (241, 245, 249), dtype=np.uint8)
        image[(np.abs(xx) >= 1) | (np.abs(yy) >= 1)] = (62, 80, 97)
        for ox, oy in self.centers:
            image[(xx-ox)**2 + (yy-oy)**2 <= OBSTACLE_RADIUS**2] = (224, 135, 57)
        image[(xx-self.goal[0])**2 + (yy-self.goal[1])**2 <= 0.06**2] = (26, 157, 94)
        x, y, angle = self.pose
        body = (xx-x)**2 + (yy-y)**2 <= 0.11**2
        image[body] = (35, 108, 177)
        for a, distance in zip(SECTOR_CENTERS, self.distances):
            t = np.linspace(0, min(distance, 2), 120)
            ray_angle = angle + math.radians(a)
            px = x + LIDAR_X*math.cos(angle) + t*np.cos(ray_angle)
            py = y + LIDAR_X*math.sin(angle) + t*np.sin(ray_angle)
            ix = np.clip(((px+1.1)/2.2*(size-1)).astype(int), 0, size-1)
            iy = np.clip(((1.1-py)/2.2*(size-1)).astype(int), 0, size-1)
            image[iy, ix] = (31, 162, 178)
        t = np.linspace(0, 0.14, 60)
        ix = np.clip(((x+t*math.cos(angle)+1.1)/2.2*(size-1)).astype(int), 0, size-1)
        iy = np.clip(((1.1-y-t*math.sin(angle))/2.2*(size-1)).astype(int), 0, size-1)
        image[iy, ix] = (20, 38, 62)
        return image

    def close(self):
        pass
