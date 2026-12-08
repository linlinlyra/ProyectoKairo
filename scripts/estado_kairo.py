"""Estado provisional de ProyectoKairo (Gazebo Transport, no ROS 2).

Consume /rango_0 ... /rango_4 (gz.msgs.Double) y /odom
(gz.msgs.Odometry); publica /estado_kairo (gz.msgs.Double_V), a 5 Hz.

Orden: [r0/2, r1/2, r2/2, r3/2, r4/2, d_meta/2.83, theta_meta/pi].
Meta fija inicial configurable. Reemplazarla por el gestor de episodios.
"""
import argparse
import math
import os
import sys
import threading
import time

INST = r"C:\gazebo\gz-ws\install"
PIXI = r"C:\gazebo\.pixi\envs\default"
sys.path.insert(0, os.path.join(INST, "lib", "python"))
_DLL_HANDLES = []
for path in (os.path.join(INST, "bin"), os.path.join(PIXI, "Library", "bin")):
    if os.path.isdir(path):
        _DLL_HANDLES.append(os.add_dll_directory(path))

from gz.transport import Node
from gz.msgs.double_pb2 import Double
from gz.msgs.double_v_pb2 import Double_V
from gz.msgs.odometry_pb2 import Odometry


def limitar(v, minimo, maximo):
    return max(minimo, min(maximo, v))


def envolver_pi(angulo):
    return math.atan2(math.sin(angulo), math.cos(angulo))


def yaw_desde_cuaternion(q):
    # Convencion ROS / Gazebo: yaw alrededor de Z.
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                      1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def main():
    parser = argparse.ArgumentParser(description="Vector de estado de 7 elementos de Kairo")
    parser.add_argument("--meta-x", type=float, default=0.75, help="Meta X en metros")
    parser.add_argument("--meta-y", type=float, default=-0.75, help="Meta Y en metros")
    args = parser.parse_args()

    candado = threading.Lock()
    distancias = [None] * 5
    tiempo_rangos = [0.0] * 5
    pose = {"x": None, "y": None, "yaw": None, "t": 0.0}

    def callback_rango(i):
        def recibir(mensaje):
            valor = float(mensaje.data)
            if not math.isfinite(valor):
                return
            with candado:
                distancias[i] = limitar(valor, 0.0, 2.0)
                tiempo_rangos[i] = time.monotonic()
        return recibir

    def recibir_odom(mensaje):
        p = mensaje.pose.position
        q = mensaje.pose.orientation
        valores = (p.x, p.y, q.x, q.y, q.z, q.w)
        if not all(math.isfinite(v) for v in valores):
            return
        with candado:
            pose.update(x=float(p.x), y=float(p.y),
                        yaw=yaw_desde_cuaternion(q), t=time.monotonic())

    nodo = Node()
    publicador = nodo.advertise("/estado_kairo", Double_V)
    if not publicador:
        raise RuntimeError("No se pudo anunciar /estado_kairo")

    callbacks = [callback_rango(i) for i in range(5)]
    for i, callback in enumerate(callbacks):
        if not nodo.subscribe(Double, f"/rango_{i}", callback):
            raise RuntimeError(f"No se pudo suscribir a /rango_{i}")
    if not nodo.subscribe(Odometry, "/odom", recibir_odom):
        raise RuntimeError("No se pudo suscribir a /odom")

    print(f"Meta provisional: ({args.meta_x:.2f}, {args.meta_y:.2f}) m")
    print("Estado: /estado_kairo (gz.msgs.Double_V), 5 Hz. Ctrl+C para detener.")
    print("Mantener activo emulador_sensores_kairo.py y Gazebo en Play.")
    try:
        while True:
            ciclo = time.monotonic()
            with candado:
                rangos = list(distancias)
                edades_rangos = [ciclo - t for t in tiempo_rangos]
                x, y, yaw, t_odom = pose["x"], pose["y"], pose["yaw"], pose["t"]
            if any(r is None for r in rangos) or any(edad > 1.0 for edad in edades_rangos) or \
               x is None or ciclo - t_odom > 1.0:
                print("Esperando cinco rangos y odometria recientes...", flush=True)
            else:
                d = math.hypot(args.meta_x - x, args.meta_y - y)
                relativo = envolver_pi(math.atan2(args.meta_y - y, args.meta_x - x) - yaw)
                vector = [limitar(r / 2.0, 0.0, 1.0) for r in rangos]
                vector.extend((limitar(d / 2.83, 0.0, 1.0), relativo / math.pi))
                mensaje = Double_V()
                mensaje.data.extend(vector)
                if not publicador.publish(mensaje):
                    print("Aviso: error publicando /estado_kairo", file=sys.stderr)
                print("estado = [" + ", ".join(f"{valor:.3f}" for valor in vector) + "]", flush=True)
            time.sleep(max(0, 0.2 - (time.monotonic() - ciclo)))
    except KeyboardInterrupt:
        print("\nEstado detenido")


if __name__ == "__main__":
    main()
