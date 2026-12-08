"""Emulador provisional de los cinco HC-SR04 en Gazebo Transport.

Lee /scan (gz.msgs.LaserScan), calcula minimos en sectores de 15 grados,
aplica ruido gaussiano configurable y publica /rango_0.../rango_4
como gz.msgs.Double a 5 Hz. NO es aun un nodo ROS 2 ni publica
sensor_msgs/Range: esa conversion se hara en la etapa de integracion ROS 2.

Ejemplo: python emulador_sensores_kairo.py --sigma 0.01 --seed 42
"""
import argparse
import math
import os
import random
import sys
import threading
import time

RAIZ_GAZEBO = r"C:\gazebo\gz-ws\install"
RAIZ_PIXI = r"C:\gazebo\.pixi\envs\default"
sys.path.insert(0, os.path.join(RAIZ_GAZEBO, "lib", "python"))
# Conservar estas referencias vivas mientras se utilicen las extensiones .pyd.
_DLL = []
for ruta in (os.path.join(RAIZ_GAZEBO, "bin"), os.path.join(RAIZ_PIXI, "Library", "bin")):
    if os.path.isdir(ruta):
        _DLL.append(os.add_dll_directory(ruta))

from gz.transport import Node
from gz.msgs.laserscan_pb2 import LaserScan
from gz.msgs.double_pb2 import Double

ANGULOS = (70.0, 35.0, 0.0, -35.0, -70.0)
ANCHO_SECTOR = math.radians(15.0)
LIMITE = 2.0


def extraer_distancias(scan):
    if not scan.ranges or scan.angle_step == 0:
        return None
    salida = []
    for centro in ANGULOS:
        a = math.radians(centro)
        validas = []
        total_rayos = 0
        for i, r in enumerate(scan.ranges):
            theta = scan.angle_min + i * scan.angle_step
            delta = math.atan2(math.sin(theta - a), math.cos(theta - a))
            if abs(delta) <= ANCHO_SECTOR / 2:
                total_rayos += 1
                if math.isfinite(r) and r > 0:
                    validas.append(float(r))
        if total_rayos == 0:
            return None  # No publicar datos inventados si falta cobertura angular.
        salida.append(min(LIMITE, min(validas)) if validas else LIMITE)
    return salida


def main():
    parser = argparse.ArgumentParser(description="Emulador de cinco sensores de Kairo")
    parser.add_argument("--sigma", type=float, default=0.0, help="Desv. estandar del ruido en metros (por defecto 0)")
    parser.add_argument("--seed", type=int, default=42, help="Semilla del ruido")
    args = parser.parse_args()
    if args.sigma < 0:
        parser.error("--sigma debe ser no negativo")
    rng = random.Random(args.seed)
    lock = threading.Lock()
    state = {"valores": None, "ultimo_scan": 0.0}

    def callback(mensaje):
        distancias = extraer_distancias(mensaje)
        if distancias is not None:
            with lock:
                state["valores"] = distancias
                state["ultimo_scan"] = time.monotonic()

    node = Node()
    publicadores = [node.advertise(f"/rango_{i}", Double) for i in range(5)]
    if not all(publicadores):
        raise RuntimeError("No se pudieron anunciar los cinco topicos")
    if not node.subscribe(LaserScan, "/scan", callback):
        raise RuntimeError("No se pudo suscribir a /scan")

    print("Kairo: leyendo /scan y publicando /rango_0 ... /rango_4 a 5 Hz")
    print("Tipo de salida: gz.msgs.Double (provisional, no ROS 2 Range)")
    print(f"Ruido sigma={args.sigma:.3f} m; semilla={args.seed}. Ctrl+C para terminar.")
    try:
        siguiente = time.monotonic()
        while True:
            ahora = time.monotonic()
            if ahora < siguiente:
                time.sleep(siguiente - ahora)
            siguiente += 0.2
            if siguiente < time.monotonic() - 0.2:
                siguiente = time.monotonic() + 0.2
            with lock:
                valores = state["valores"]
                antiguedad = time.monotonic() - state["ultimo_scan"]
            if valores is None or antiguedad > 1.0:
                print("Sin escaneo reciente: no se publican mediciones.", flush=True)
                continue
            result = [max(0.0, min(LIMITE, x + rng.gauss(0, args.sigma))) for x in valores]
            for pub, d in zip(publicadores, result):
                msg = Double()
                msg.data = d
                if not pub.publish(msg):
                    print("Aviso: fallo al publicar una medicion", file=sys.stderr)
            print(" | ".join(f"rango_{i} ({a:+.0f}°): {d:.3f} m" for i, (a, d) in enumerate(zip(ANGULOS, result))), flush=True)
    except KeyboardInterrupt:
        print("\nEmulador detenido")


if __name__ == "__main__":
    main()
