"""Prueba de integración con Gazebo. Recibe una COPIA temporal del escenario."""
import json
import math
from pathlib import Path
import sys
import time

import rclpy
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Range
from std_msgs.msg import Float64MultiArray


def main():
    path = Path(sys.argv[1])
    original = path.read_text()
    config = json.loads(original)
    rclpy.init()
    node = rclpy.create_node('verificar_estado_ros')
    states, odoms = [], []
    ranges = [[] for _ in range(5)]

    def state(msg):
        assert len(msg.data) == 7
        assert all(math.isfinite(v) for v in msg.data)
        assert all(0 <= v <= 1 for v in msg.data[:6]) and -1 <= msg.data[6] <= 1
        states.append((time.monotonic(), list(msg.data)))

    node.create_subscription(Float64MultiArray, '/estado_kairo', state, 10)
    node.create_subscription(Odometry, '/odom', odoms.append, qos_profile_sensor_data)
    for i in range(5):
        node.create_subscription(Range, f'/rango_{i}', lambda msg, i=i: ranges[i].append(msg.range), 10)

    def wait_for(predicate, timeout=50):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and not predicate():
            rclpy.spin_once(node, timeout_sec=0.05)
        assert predicate(), f'Timeout: estados={len(states)}, odom={len(odoms)}, rangos={[len(r) for r in ranges]}'

    def spin_for(seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.05)

    def write_config(content):
        tmp = path.with_suffix('.tmp')
        tmp.write_text(content)
        tmp.replace(path)

    try:
        wait_for(lambda: len(states) >= 12 and odoms and all(ranges))
        initial = states[-1][1]
        # Escenario de arranque: robot quieto en (-0.75, 0), meta (0, 0).
        assert abs(odoms[-1].pose.pose.position.x) < 0.02, 'Odom no comienza cerca de cero'
        assert abs(initial[5] - 0.75/2.83) < 0.005
        assert abs(initial[6]) < 0.01
        for i in range(5):
            assert any(abs(initial[i] - r/2) < 1e-6 for r in ranges[i][-30:])

        config['meta'] = {'x': -0.75, 'y': 0.75}
        write_config(json.dumps(config))
        wait_for(lambda: states and abs(states[-1][1][6] - 0.5) < 0.01)
        left = states[-1][1]
        assert abs(left[5] - 0.75/2.83) < 0.005

        # Un archivo inválido suspende la salida; no conserva la meta anterior.
        write_config('{')
        spin_for(1.5)
        count = len(states)
        spin_for(0.7)
        assert len(states) == count, 'Se publicó estado con configuración inválida'
        write_config(original)
        wait_for(lambda: len(states) > count and abs(states[-1][1][6]) < 0.01)

        print(json.dumps({'estados_recibidos': len(states), 'estado_inicial': initial,
                          'estado_meta_izquierda': left,
                          'meta_dinamica': True, 'suspension_json_invalido': True,
                          'recuperacion': True}, indent=2), flush=True)
    finally:
        write_config(original)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
