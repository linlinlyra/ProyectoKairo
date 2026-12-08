"""Con simulador, bridge y emulador activos, verifica los cinco Range sin ruido."""
import json
import math
import time

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan, Range

from kairo_control.emulador_sensores import ANGULOS, ANCHO, extraer_distancias


def main():
    # Casos geométricos independientes: barrido 0..359, orden de sectores,
    # alcance, retornos inválidos y cobertura incompleta.
    scan = LaserScan()
    scan.angle_min = 0.0
    scan.angle_increment = math.pi / 180
    scan.range_min, scan.range_max = 0.01, 3.5
    scan.ranges = [math.inf] * 360
    for angle, value in zip((70, 35, 0, 325, 290), (0.3, 0.6, 0.9, 1.2, 1.5)):
        scan.ranges[angle] = value
    assert all(abs(a - b) < 1e-6 for a, b in zip(extraer_distancias(scan), (0.3, 0.6, 0.9, 1.2, 1.5)))
    scan.ranges = [math.inf] * 360
    assert extraer_distancias(scan) == [2.0] * 5
    scan.ranges = [math.nan] * 360
    assert extraer_distancias(scan) is None
    scan.ranges = [1.0] * 10
    assert extraer_distancias(scan) is None

    rclpy.init()
    node = rclpy.create_node('verificar_rangos_ros')
    readings = [[] for _ in ANGULOS]
    scans = {}

    def key(stamp):
        return stamp.sec * 1_000_000_000 + stamp.nanosec

    def receive_scan(msg):
        scans[key(msg.header.stamp)] = extraer_distancias(msg)
        if len(scans) > 200:
            del scans[min(scans)]

    def callback(i):
        def receive(msg):
            readings[i].append(msg)
        return receive

    node.create_subscription(LaserScan, '/scan', receive_scan, qos_profile_sensor_data)
    for i in range(5):
        node.create_subscription(Range, f'/rango_{i}', callback(i), 10)
    try:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline and min(map(len, readings)) < 12:
            rclpy.spin_once(node, timeout_sec=0.1)
        summary = []
        for i, messages in enumerate(readings):
            assert len(messages) >= 12, f'Faltan mensajes de /rango_{i}: {len(messages)}'
            matched = 0
            for msg in messages:
                assert msg.header.frame_id == f'kairo_rango_{i}'
                assert msg.radiation_type == Range.ULTRASOUND
                assert abs(msg.field_of_view - ANCHO) < 1e-6
                assert msg.min_range == 0 and msg.max_range == 2
                assert math.isfinite(msg.range) and 0 <= msg.range <= 2
                original = scans.get(key(msg.header.stamp))
                if original is not None:
                    assert abs(msg.range - original[i]) < 1e-6, 'Rango distinto del mínimo del sector (usar sigma:=0.0)'
                    matched += 1
            assert matched >= 5, f'Insuficientes escaneos coincidentes para /rango_{i}'
            times = [key(msg.header.stamp) * 1e-9 for msg in messages]
            frequency = (len(times) - 1) / (times[-1] - times[0])
            assert 4.5 < frequency < 5.5, f'Frecuencia inesperada: {frequency}'
            summary.append({'topico': f'/rango_{i}', 'mensajes': len(messages),
                            'hz_simulados': round(frequency, 3),
                            'ultimo_rango_m': round(messages[-1].range, 4),
                            'comparaciones_scan': matched})
        print(json.dumps(summary, indent=2), flush=True)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
