"""Estado provisional de ProyectoKairo (Gazebo Transport, no ROS 2).

Consume /rango_0 ... /rango_4 (gz.msgs.Double) y la pose GLOBAL
de Kairo desde /world/arena_2x2/pose/info (gz.msgs.Pose_V).
Publica /estado_kairo (gz.msgs.Double_V), a 5 Hz.

Orden: [r0/2, r1/2, r2/2, r3/2, r4/2, d_meta/2.83, theta_meta/pi].
Meta dinámica leída de resultados/escenario_actual.json, actualizado por el gestor.
"""
import argparse
import json
from pathlib import Path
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
from gz.msgs.pose_v_pb2 import Pose_V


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
    parser.add_argument("--escenario", type=Path, default=Path(r"C:\ProyectoKairo\resultados\escenario_actual.json"), help="JSON que publica el gestor de episodios")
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

    def recibir_poses_globales(mensaje):
        # Pose_V contiene muchos modelos, links y visuales. Usar solo el
        # modelo con nombre EXACTO Kairo (no sus enlaces ni los cilindros).
        for entidad in mensaje.pose:
            if entidad.name != "Kairo":
                continue
            p = entidad.position
            q = entidad.orientation
            valores = (p.x, p.y, q.x, q.y, q.z, q.w)
            if not all(math.isfinite(v) for v in valores):
                return
            if (q.x*q.x + q.y*q.y + q.z*q.z + q.w*q.w) < 1e-12:
                return
            with candado:
                pose.update(x=float(p.x), y=float(p.y),
                            yaw=yaw_desde_cuaternion(q), t=time.monotonic())
            return

    nodo = Node()
    publicador = nodo.advertise("/estado_kairo", Double_V)
    if not publicador:
        raise RuntimeError("No se pudo anunciar /estado_kairo")

    callbacks = [callback_rango(i) for i in range(5)]
    for i, callback in enumerate(callbacks):
        if not nodo.subscribe(Double, f"/rango_{i}", callback):
            raise RuntimeError(f"No se pudo suscribir a /rango_{i}")
    topico_pose = "/world/arena_2x2/pose/info"
    if not nodo.subscribe(Pose_V, topico_pose, recibir_poses_globales):
        raise RuntimeError(f"No se pudo suscribir a {topico_pose}")

    print(f"Esperando la meta dinámica de {args.escenario}")
    ultima_version = None
    meta_actual = None
    meta_id = None
    print("Estado: /estado_kairo (gz.msgs.Double_V), 5 Hz. Ctrl+C para detener.")
    print("Mantener activo emulador_sensores_kairo.py y Gazebo en Play.")
    print("Pose de Kairo: /world/arena_2x2/pose/info (marco global); no /odom")
    try:
        while True:
            ciclo = time.monotonic()
            # Leer meta en cada ciclo: evita perder actualizaciones aunque el JSON
            # se reemplace en lugar de editarse. Archivo pequeño, coste bajo a 5 Hz.
            try:
                escenario = json.loads(args.escenario.read_text(encoding="utf-8"))
                nueva_meta = (float(escenario["meta"]["x"]), float(escenario["meta"]["y"]))
                if not all(math.isfinite(v) and abs(v) <= 1.0 for v in nueva_meta):
                    raise ValueError("Meta fuera de límites")
                nuevo_id = (escenario.get("semilla"), escenario.get("episodio"))
                if meta_actual != nueva_meta or meta_id != nuevo_id:
                    meta_actual, meta_id = nueva_meta, nuevo_id
                    print(f"Meta actualizada: {meta_actual}, semilla={meta_id[0]}, episodio={meta_id[1]}", flush=True)
            except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                # No publicar un estado con una meta potencialmente antigua.
                meta_actual = None
                if ultima_version != str(exc):
                    print(f"Esperando JSON de escenario válido: {exc}", flush=True)
                    ultima_version = str(exc)
            with candado:
                rangos = list(distancias)
                edades_rangos = [ciclo - t for t in tiempo_rangos]
                x, y, yaw, t_pose = pose["x"], pose["y"], pose["yaw"], pose["t"]
            if any(r is None for r in rangos) or any(edad > 1.0 for edad in edades_rangos) or \
               x is None or ciclo - t_pose > 1.0 or meta_actual is None:
                print("Esperando cinco rangos y pose global de Kairo recientes...", flush=True)
            else:
                mx, my = meta_actual
                d = math.hypot(mx - x, my - y)
                relativo = envolver_pi(math.atan2(my - y, mx - x) - yaw)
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
