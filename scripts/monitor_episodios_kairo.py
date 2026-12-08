"""ProyectoKairo — monitor provisional de fin de episodio (Gazebo Transport).

Lee la pose GLOBAL de Kairo, el LiDAR COMPLETO y el reloj de simulacion.
Condiciones: distancia a meta < 0.15 m, min(/scan) < 0.13 m,
o 300 decisiones de 0.2 s de tiempo SIMULADO.

No reinicia automaticamente, no modifica el SDF y no sustituye a ROS 2.
Uso: python monitor_episodios_kairo.py
"""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

INST = r"C:\gazebo\gz-ws\install"
PIXI = r"C:\gazebo\.pixi\envs\default"
sys.path.insert(0, os.path.join(INST, "lib", "python"))
_DLL = []
for folder in (os.path.join(INST, "bin"), os.path.join(PIXI, "Library", "bin")):
    if os.path.isdir(folder):
        _DLL.append(os.add_dll_directory(folder))

from gz.transport import Node
from gz.msgs.pose_v_pb2 import Pose_V
from gz.msgs.laserscan_pb2 import LaserScan
from gz.msgs.clock_pb2 import Clock

DT = 0.2
MAX_PASOS = 300
META_UMBRAL = 0.15
COLISION_UMBRAL = 0.13


def distancia(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def min_scan_valido(msg):
    # Retornos no finitos y fuera del alcance declarado NO se interpretan
    # como colisiones. Este criterio debe revisarse ante lecturas invalidas.
    vals = [float(v) for v in msg.ranges
            if math.isfinite(v) and float(v) > 0 and
            float(v) >= float(msg.range_min) and
            (float(msg.range_max) <= 0 or float(v) <= float(msg.range_max))]
    return min(vals) if vals else None


def guardar_json_atomico(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    tmp.replace(path)


def detener_kairo():
    # gz es gz.BAT en Windows; cmd.exe permite ejecutarlo desde subprocess.
    exe = shutil.which('gz')
    if not exe:
        return 'No se encontro gz en PATH; detener manualmente'
    cmd = ['gz', 'topic', '-t', '/cmd_vel', '-m', 'gz.msgs.Twist',
           '-p', 'linear: {x: 0.0}, angular: {z: 0.0}']
    try:
        proc = subprocess.run(subprocess.list2cmdline(cmd) if os.name == 'nt' else cmd,
                              shell=(os.name == 'nt'), capture_output=True,
                              text=True, timeout=8, check=False)
        return 'Velocidad cero enviada' if proc.returncode == 0 else f'Advertencia: {proc.stderr.strip()}'
    except (OSError, subprocess.TimeoutExpired) as err:
        return f'No se pudo detener por consola: {err}'


def main():
    ap = argparse.ArgumentParser(description='Monitor de fin de episodio de Kairo')
    ap.add_argument('--escenario', type=Path,
                    default=Path(r'C:\ProyectoKairo\resultados\escenario_actual.json'))
    ap.add_argument('--resultados', type=Path,
                    default=Path(r'C:\ProyectoKairo\resultados'))
    ap.add_argument('--no-detener', action='store_true', help='No enviar velocidad cero al finalizar')
    args = ap.parse_args()

    # Cargar UNA sola configuracion para evitar mezclar mediciones de episodios
    # distintos. Para cambiar de episodio, detener monitor, aplicar gestor y
    # ejecutar monitor otra vez.
    try:
        config = json.loads(args.escenario.read_text(encoding='utf-8'))
        if not config.get('aplicado_en_gazebo', False):
            raise ValueError('El escenario no esta marcado como aplicado en Gazebo')
        meta = (float(config['meta']['x']), float(config['meta']['y']))
        semilla, episodio = int(config['semilla']), int(config['episodio'])
    except (OSError, ValueError, KeyError, TypeError) as ex:
        raise SystemExit(f'ERROR escenario: {ex}. Ejecuta primero el gestor de episodios.')

    lock = threading.Lock()
    estado = {'pose': None, 'pose_wall': 0.0,
              'scan': None, 'scan_wall': 0.0,
              'sim': None, 'clock_wall': 0.0}

    def poses_cb(msg):
        for p in msg.pose:
            if p.name == 'Kairo':
                xy = (float(p.position.x), float(p.position.y))
                if all(math.isfinite(v) for v in xy):
                    with lock:
                        estado['pose'] = xy
                        estado['pose_wall'] = time.monotonic()
                return

    def scan_cb(msg):
        d = min_scan_valido(msg)
        with lock:
            estado['scan'] = d
            estado['scan_wall'] = time.monotonic()

    def clock_cb(msg):
        sec = float(msg.sim.sec) + float(msg.sim.nsec) / 1e9
        if math.isfinite(sec):
            with lock:
                estado['sim'] = sec
                estado['clock_wall'] = time.monotonic()

    node = Node()
    topics = [(Pose_V, '/world/arena_2x2/pose/info', poses_cb),
              (LaserScan, '/scan', scan_cb),
              (Clock, '/world/arena_2x2/clock', clock_cb)]
    for typ, topic, cb in topics:
        if not node.subscribe(typ, topic, cb):
            raise SystemExit(f'ERROR: no se pudo subscribir a {topic}')

    print(f'Monitor listo: semilla={semilla}, episodio={episodio}, meta={meta}')
    print('Gazebo debe estar en Play. No ejecutar el gestor mientras este monitor esta activo.')
    print('Criterios: meta < 0.15 m; minimo de /scan < 0.13 m; 300 pasos a 5 Hz.')
    print('AVISO: /scan mide desde el sensor, no necesariamente desde el centro del robot.')

    inicio_sim = None
    ultimo_paso = -1
    ultimo_aviso = 0.0
    try:
        while True:
            time.sleep(0.025)
            wall = time.monotonic()
            # Abortar si el manifiesto cambia mientras monitorizamos.
            try:
                config_actual = json.loads(args.escenario.read_text(encoding='utf-8'))
                if (int(config_actual['semilla']), int(config_actual['episodio'])) != (semilla, episodio):
                    print('El episodio cambio: deteniendo monitor para evitar mezclar resultados.')
                    return 2
            except (OSError, ValueError, KeyError, TypeError):
                print('Escenario actual no disponible: monitor detenido.')
                return 2
            with lock:
                x = estado['pose']
                rango = estado['scan']
                sim = estado['sim']
                ts_pose = estado['pose_wall']
                ts_scan = estado['scan_wall']
                ts_clock = estado['clock_wall']
            # Un escaneo sin retornos validos no permite evaluar la colision.
            ready = (x is not None and rango is not None and sim is not None
                     and wall - ts_pose < 1.0 and wall - ts_scan < 1.0
                     and wall - ts_clock < 1.0)
            if not ready:
                if wall - ultimo_aviso >= 3.0:
                    print('Esperando pose global, /scan y reloj de simulacion recientes...')
                    ultimo_aviso = wall
                continue
            if inicio_sim is None:
                inicio_sim = sim
                print(f'Inicio de monitorizacion en t_sim={inicio_sim:.3f} s')
            if sim < inicio_sim - 0.001:
                print('El reloj de simulacion retrocedio: abortando para evitar datos invalidos.')
                return 2
            paso = min(MAX_PASOS, int((sim - inicio_sim + 1e-8) / DT))
            if paso <= ultimo_paso:
                continue
            ultimo_paso = paso
            d = distancia(x, meta)
            # Prioridad: colision, meta, maximo de pasos. Registrar si coinciden.
            colision = rango < COLISION_UMBRAL
            exito = d < META_UMBRAL
            agotado = paso >= MAX_PASOS
            razon = ('colision' if colision else
                     'meta' if exito else
                     'tiempo_agotado' if agotado else None)
            if paso % 5 == 0 or razon:
                print(f'paso={paso:03d}/{MAX_PASOS}, t={sim-inicio_sim:.2f} s, '
                      f'd_meta={d:.3f} m, min_scan={rango:.3f} m', flush=True)
            if razon:
                resultado = {'semilla': semilla, 'episodio': episodio,
                             'resultado': razon,
                             'pasos': paso,
                             'tiempo_simulado_s': round(sim - inicio_sim, 4),
                             'distancia_meta_m': round(d, 5),
                             'min_scan_m': round(rango, 5),
                             'robot_global_x_m': round(x[0], 5),
                             'robot_global_y_m': round(x[1], 5),
                             'nota': 'Colision provisional inferida de LiDAR en marco del sensor; no contacto fisico medido'}
                salida = args.resultados / f'fin_episodio_{episodio:03d}_seed_{semilla}.json'
                guardar_json_atomico(salida, resultado)
                print(f'FIN DE EPISODIO: {razon.upper()} | Guardado: {salida}')
                if not args.no_detener:
                    print(detener_kairo())
                return 0
    except KeyboardInterrupt:
        print('\nMonitor detenido manualmente (sin registrar fin de episodio).')
        return 130


if __name__ == '__main__':
    sys.exit(main())
