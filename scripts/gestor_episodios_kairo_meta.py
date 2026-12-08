"""ProyectoKairo: generador reproducible y reubicación de escenarios en Gazebo.

Versión de integración 1: coloca seis cilindros y Kairo mediante set_pose,
verifica un camino en una rejilla aproximada y guarda un manifiesto JSON.
No restablece todavía el reloj, las velocidades internas ni /odom.
"""
import argparse
import json
import math
import random
import re
import os
import subprocess
import sys
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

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


def invocar_gz(args):
    try:
        # gz es un archivo .BAT en Windows. Ejecutar mediante cmd.exe;
        # todos los argumentos provienen exclusivamente del programa.
        p = subprocess.run(subprocess.list2cmdline(args) if os.name == 'nt' else args,
                           shell=(os.name == 'nt'), text=True,
                           capture_output=True, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f'No pudo ejecutarse Gazebo: {exc}') from exc
    return p


def set_pose(nombre, x, y, z, yaw=0):
    qw, qz = math.cos(yaw / 2), math.sin(yaw / 2)
    req = (f'name: "{nombre}", position: {{x: {x}, y: {y}, z: {z}}}, '
           f'orientation: {{x: 0, y: 0, z: {qz:.9f}, w: {qw:.9f}}}')
    cmd = ['gz', 'service', '-s', '/world/arena_2x2/set_pose',
           '--reqtype', 'gz.msgs.Pose', '--reptype', 'gz.msgs.Boolean',
           '--timeout', '3000', '--req', req]
    p = invocar_gz(cmd)
    output = p.stdout + '\n' + p.stderr
    if p.returncode != 0 or not re.search(r'\bdata\s*:\s*true\b', output, re.I):
        raise RuntimeError(f'Fallo set_pose para {nombre}: {output.strip() or "sin respuesta"}')


def detener_robot():
    p = invocar_gz(['gz', 'topic', '-t', '/cmd_vel', '-m', 'gz.msgs.Twist',
                    '-p', 'linear: {x: 0.0}, angular: {z: 0.0}'])
    if p.returncode != 0:
        print('ADVERTENCIA: no se pudo enviar velocidad cero:', p.stderr.strip())


def main():
    ap = argparse.ArgumentParser(description='Generar y aplicar episodios reproducibles a ProyectoKairo')
    ap.add_argument('--seed', type=int, default=42, help='Semilla inicial, por defecto 42')
    ap.add_argument('--episodio', type=int, default=1, help='Número de episodio, por defecto 1')
    ap.add_argument('--salida', default=r'C:\ProyectoKairo\resultados', help='Directorio de manifiestos')
    ap.add_argument('--dry-run', action='store_true', help='Solo generar JSON; no tocar Gazebo')
    args = ap.parse_args()
    if args.episodio < 0:
        ap.error('--episodio debe ser >= 0')
    data = crear_escenario(args.seed, args.episodio)
    print(f'Escenario semilla={args.seed}, episodio={args.episodio}')
    for o in data['obstaculos']:
        print(f"  {o['nombre']}: ({o['x']:+.3f}, {o['y']:+.3f})")
    rob, meta = data['robot'], data['meta']
    print(f"  Kairo: ({rob['x']:+.3f}, {rob['y']:+.3f}), yaw={rob['yaw_rad']:+.3f} rad")
    print(f"  Meta:  ({meta['x']:+.3f}, {meta['y']:+.3f})")
    if args.dry_run:
        data['aplicado_en_gazebo'] = False
    else:
        print('Aplicando al simulador... No enviar comandos de movimiento durante el cambio.')
        detener_robot()
        try:
            for o in data['obstaculos']:
                set_pose(o['nombre'], o['x'], o['y'], o['z'])
                print('  OK', o['nombre'])
            set_pose('Kairo', rob['x'], rob['y'], rob['z'], rob['yaw_rad'])
            print('  OK Kairo')
            set_pose('meta_visual', meta['x'], meta['y'], 0.012)
            print('  OK meta_visual')
            detener_robot()
        except RuntimeError as exc:
            print('ERROR:', exc, file=sys.stderr)
            print('El escenario puede haber quedado parcialmente cambiado.', file=sys.stderr)
            return 1
        data['aplicado_en_gazebo'] = True
        data['fecha_utc'] = datetime.now(timezone.utc).isoformat()
    path = Path(args.salida)
    path.mkdir(parents=True, exist_ok=True)
    target = path / f'episodio_{args.episodio:03d}_seed_{args.seed}.json'
    texto = json.dumps(data, indent=2, ensure_ascii=False) + '\n'
    target.write_text(texto, encoding='utf-8')
    print('Guardado:', target)
    # Escribir el puntero al episodio vigente ÚNICAMENTE tras éxito en Gazebo.
    if data['aplicado_en_gazebo']:
        actual = path / 'escenario_actual.json'
        temporal = path / 'escenario_actual.tmp'
        temporal.write_text(texto, encoding='utf-8')
        temporal.replace(actual)
        print('Meta dinámica actualizada:', actual)
    print('AVISO: set_pose no equivale a reiniciar por completo física, /odom o el reloj del episodio.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
