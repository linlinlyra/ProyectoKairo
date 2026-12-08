"""Prueba de lecturas de cinco sectores de LiDAR en Gazebo Jetty/Windows.

No publica todavía los tópicos ROS 2 /rango_0 ... /rango_4.
"""
import math
import os
import sys
import threading
import time

GAZEBO = r"C:\gazebo\gz-ws\install"
PIXI = r"C:\gazebo\.pixi\envs\default"

# Las bibliotecas Python compiladas no se agregan solas a sys.path.
sys.path.insert(0, os.path.join(GAZEBO, "lib", "python"))

# Conservar las referencias: de lo contrario se cierran los directorios DLL.
_dll_dirs = [
    os.add_dll_directory(os.path.join(GAZEBO, "bin")),
    os.add_dll_directory(os.path.join(PIXI, "Library", "bin")),
]

from gz.transport import Node
from gz.msgs.laserscan_pb2 import LaserScan

CENTROS_GRADOS = (70, 35, 0, -35, -70)
SEMIAPERTURA_GRADOS = 7.5
ALCANCE_M = 2.0

ultimo = None
candado = threading.Lock()


def calcular_sectores(msg):
    """Cinco mínimos del escaneo, usando ángulos relativos al frente del robot."""
    salida = []
    incremento = float(msg.angle_step)
    if incremento == 0 or len(msg.ranges) == 0:
        return None
    for centro in CENTROS_GRADOS:
        centro_rad = math.radians(centro)
        semi_rad = math.radians(SEMIAPERTURA_GRADOS)
        mediciones = []
        muestras_sector = 0
        for indice, distancia in enumerate(msg.ranges):
            angulo = float(msg.angle_min) + indice * incremento
            delta = math.atan2(math.sin(angulo - centro_rad),
                               math.cos(angulo - centro_rad))
            if abs(delta) <= semi_rad:
                muestras_sector += 1
                if math.isfinite(distancia) and distancia > 0:
                    mediciones.append(float(distancia))
        if muestras_sector == 0:
            salida.append(None)
        else:
            salida.append(min(ALCANCE_M, min(mediciones)) if mediciones else ALCANCE_M)
    return salida


def recibir_scan(mensaje):
    global ultimo
    valores = calcular_sectores(mensaje)
    if valores is not None:
        with candado:
            ultimo = valores


def main():
    nodo = Node()
    if not nodo.subscribe(LaserScan, "/scan", recibir_scan):
        raise RuntimeError("No se pudo crear la suscripción a /scan")
    print("Suscrito a /scan. Inicia Gazebo y pulsa Play.")
    print("Valores cada 0.2 s; Ctrl+C para salir. '--' indica sector no cubierto.")
    try:
        while True:
            time.sleep(0.2)
            with candado:
                valores = None if ultimo is None else list(ultimo)
            if valores is None:
                print("Esperando mediciones LiDAR...", flush=True)
                continue
            texto = " | ".join(
                f"rango_{i} ({a:+}°): {v:.3f} m" if v is not None
                else f"rango_{i} ({a:+}°): --"
                for i, (a, v) in enumerate(zip(CENTROS_GRADOS, valores))
            )
            print(texto, flush=True)
    except KeyboardInterrupt:
        print("\nPrueba detenida.")


if __name__ == "__main__":
    main()
