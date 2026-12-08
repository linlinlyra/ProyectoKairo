"""Generador geométrico reproducible reutilizado del gestor original de Kairo."""
import math
import random
from collections import deque

N_OBSTACLES = 6
HALF_ARENA = 1.0
R_OBSTACULO = 0.075
R_ROBOT_SEGURIDAD = 0.13  # aproximación conservadora del radio del robot
MARGEN = 0.025
INFLADO = R_OBSTACULO + R_ROBOT_SEGURIDAD + MARGEN
RES = 0.05
# Zona central para centros de objetos. Dejar separación del borde / paredes.
LIM_ROBOT = HALF_ARENA - R_ROBOT_SEGURIDAD - MARGEN
LIM_OBS = HALF_ARENA - R_OBSTACULO - MARGEN


def d(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def camino_libre(obstaculos, inicio, meta):
    """Comprobar conectividad del centro del robot en rejilla de 5 cm.

    Esto verifica factibilidad geométrica aproximada, no física dinámica.
    """
    low = -LIM_ROBOT
    count = int((2 * LIM_ROBOT) / RES) + 1

    def cell(p):
        ix = round((p[0] - low) / RES)
        iy = round((p[1] - low) / RES)
        return (max(0, min(count - 1, ix)), max(0, min(count - 1, iy)))

    def free(c):
        x, y = low + RES*c[0], low + RES*c[1]
        if abs(x) > LIM_ROBOT or abs(y) > LIM_ROBOT:
            return False
        return all(math.hypot(x - ox, y - oy) > INFLADO for ox, oy in obstaculos)

    s, g = cell(inicio), cell(meta)
    if not free(s) or not free(g):
        return False
    todo = deque([s]); seen = {s}
    while todo:
        u = todo.popleft()
        if u == g:
            return True
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            v = (u[0] + dx, u[1] + dy)
            if 0 <= v[0] < count and 0 <= v[1] < count and v not in seen and free(v):
                seen.add(v); todo.append(v)
    return False


def crear_escenario(semilla, episodio):
    # Independiente del orden de llamada: misma pareja (semilla, episodio) -> mismo escenario.
    rng = random.Random(f'{semilla}:episodio:{episodio}')
    for intento in range(1000):
        obs = []
        for _ in range(N_OBSTACLES):
            for _ in range(300):
                p = (round(rng.uniform(-LIM_OBS, LIM_OBS), 3),
                     round(rng.uniform(-LIM_OBS, LIM_OBS), 3))
                if all(d(p, q) >= 2*R_OBSTACULO + 0.12 for q in obs):
                    obs.append(p)
                    break
            else:
                break
        if len(obs) != N_OBSTACLES:
            continue
        def punto_robot():
            for _ in range(500):
                p = (round(rng.uniform(-LIM_ROBOT, LIM_ROBOT), 3),
                     round(rng.uniform(-LIM_ROBOT, LIM_ROBOT), 3))
                if all(d(p, q) > INFLADO + 0.03 for q in obs):
                    return p
            return None
        start = punto_robot()
        if start is None:
            continue
        goal = punto_robot()
        if goal is None or d(start, goal) < 0.6:
            continue
        if camino_libre(obs, start, goal):
            yaw = round(rng.uniform(-math.pi, math.pi), 5)
            return {
                'semilla': semilla, 'episodio': episodio,
                'mundo': 'arena_2x2', 'resolucion_m': RES,
                'robot': {'nombre': 'Kairo', 'x': start[0], 'y': start[1], 'z': 0.10, 'yaw_rad': yaw},
                'meta': {'x': goal[0], 'y': goal[1]},
                'obstaculos': [
                    {'nombre': f'cilindro_{i:02d}', 'x': p[0], 'y': p[1], 'z': 0.125}
                    for i, p in enumerate(obs, start=1)
                ],
                'verificacion': 'Conectividad aproximada en rejilla 0.05 m, obstaculos inflados',
                'intentos': intento + 1,
            }
    raise RuntimeError('No se encontró un escenario válido tras 1000 intentos')


