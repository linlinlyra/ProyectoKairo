"""Mensajes ROS controlados: duración, pausa, errores y separación de episodios."""
import json
import math
from pathlib import Path
import sys
import time
from uuid import uuid4

import rclpy
from nav_msgs.msg import Odometry
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan

from kairo_control.gestor_episodios import guardar_json
from kairo_control.monitor_episodios import MonitorEpisodios


def main():
    root = Path(sys.argv[1])
    guardar_json(root / 'escenario_actual.json', {
        'estado': 'listo', 'aplicado_en_gazebo': True, 'semilla': 42, 'episodio': 999,
        'ejecucion_id': 'episodio_de_sesion_anterior', 'inicio_sim_ns': 0,
        'meta': {'x': 1., 'y': 0.},
        'odom_en_mundo': {'x': 0., 'y': 0., 'yaw_rad': 0., 'frame_id': 'odom'},
    })
    rclpy.init(args=['--ros-args', '-p', f'salida:={root}'])
    monitor = MonitorEpisodios()
    harness = Node('prueba_monitor')
    executor = SingleThreadedExecutor()
    executor.add_node(monitor)
    executor.add_node(harness)
    clock_pub = harness.create_publisher(Clock, '/clock', 10)
    scan_pub = harness.create_publisher(LaserScan, '/scan', 10)
    odom_pub = harness.create_publisher(Odometry, '/odom', 10)
    sim = 10_000_000_000
    results = []

    def spin(seconds=0.04):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            executor.spin_once(timeout_sec=0.002)

    def publish(front=2.0, x=0.0, scan=True, advance=200_000_000):
        nonlocal sim
        sim += advance
        msg = Clock()
        msg.clock.sec, msg.clock.nanosec = divmod(sim, 1_000_000_000)
        clock_pub.publish(msg)
        odom = Odometry()
        odom.header.stamp = msg.clock
        odom.header.frame_id = 'odom'
        odom.pose.pose.orientation.w = 1.0
        odom.pose.pose.position.x = float(x)
        odom_pub.publish(odom)
        if scan:
            laser = LaserScan()
            laser.header.stamp = msg.clock
            laser.header.frame_id = 'base_scan'
            laser.angle_increment = 2 * math.pi / 360
            laser.range_min, laser.range_max = 0.01, 3.5
            laser.ranges = [2.0] * 360
            laser.ranges[0] = front
            scan_pub.publish(laser)
        spin()

    def prepare(episode, goal=1.0):
        uid = uuid4().hex
        config = {'estado': 'listo', 'aplicado_en_gazebo': True, 'semilla': 42,
                  'episodio': episode, 'ejecucion_id': uid, 'inicio_sim_ns': sim,
                  'publicar_desde_ns': sim, 'meta': {'x': goal, 'y': 0.0},
                  'odom_en_mundo': {'x': 0.0, 'y': 0.0, 'yaw_rad': 0.0, 'frame_id': 'odom'}}
        guardar_json(root / 'escenario_actual.json', config)
        spin(0.12)
        return root / 'evaluaciones/manual' / uid / 'resultado.json'

    def result(path, expected):
        assert path.exists(), f'No se guardó {expected}'
        data = json.loads(path.read_text())
        assert data['resultado'] == expected, data
        assert (path.parent / 'trayectoria.csv').exists()
        assert (path.parent / 'decisiones.csv').exists()
        results.append({'resultado': expected, 'pasos': data['pasos'],
                        'tiempo_simulado_s': data['tiempo_simulado_s'],
                        'longitud_m': data['longitud_trayectoria_m']})
        return data

    try:
        spin(0.4)
        for _ in range(3):
            publish()
        assert monitor.config is None and not monitor.done
        assert not list(root.glob('evaluaciones/**/resultado.json'))
        path = prepare(1, goal=0.0)
        for _ in range(4):
            publish()
        result(path, 'meta')

        path = prepare(2)
        for _ in range(4):
            publish(front=0.15)
        result(path, 'colision')

        path = prepare(3)
        for _ in range(3):
            publish()
        # Pausa del reloj: el tiempo de pared no consume pasos.
        for _ in range(15):
            publish(advance=0)
        assert not path.exists()
        start = monitor.start_ns
        assert start is not None
        while sim - start <= 61_000_000_000 and not path.exists():
            publish(x=min(0.6, (sim - start)*1e-11))
        data = result(path, 'tiempo_agotado')
        assert data['pasos'] == 300 and data['tiempo_simulado_s'] == 60.0
        assert 0.57 < data['longitud_trayectoria_m'] < 0.63
        before = path.read_bytes()
        for _ in range(5):
            publish()
        assert path.read_bytes() == before, 'Se sobrescribió una ejecución terminada'

        path = prepare(4)
        for _ in range(3):
            publish()
        guardar_json(root / 'escenario_actual.json', {'estado': 'reiniciando'})
        spin(0.15)
        data = result(path, 'interrumpido_por_reinicio')
        assert not data['episodio_valido']

        path = prepare(5)
        for _ in range(3):
            publish()
        for _ in range(10):
            publish(scan=False)
        data = result(path, 'datos_no_disponibles')
        assert not data['episodio_valido']

        path = prepare(6)
        for _ in range(3):
            publish()
        publish(advance=-500_000_000)
        data = result(path, 'reloj_reiniciado')
        assert not data['episodio_valido']
        print(json.dumps({'casos_ros': results, 'pausa_verificada': True,
                          'sin_sobrescritura': True, 'ignora_sesion_anterior': True}, indent=2), flush=True)
    finally:
        monitor.cerrar()
        executor.shutdown()
        monitor.destroy_node()
        harness.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
