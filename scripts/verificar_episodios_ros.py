"""Tres colocaciones reales: episodio 1, 2 y repetición de 1."""
import json
import math
from pathlib import Path
import sys

import rclpy
from geometry_msgs.msg import Twist
from std_msgs.msg import Float64MultiArray

from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios


def main():
    salida = Path(sys.argv[1])
    rclpy.init()
    node = GestorEpisodios()
    states = []
    node.create_subscription(Float64MultiArray, '/estado_kairo', lambda msg: states.append(list(msg.data)), 10)
    results = []
    try:
        for episode in (1, 2, 1):
            data = node.aplicar(crear_escenario(42, episode), salida)
            states.clear()
            node.esperar(lambda: len(states) >= 3, timeout=30, detalle='estado tras el reinicio')
            state = states[-1]
            assert len(state) == 7 and all(math.isfinite(v) for v in state)
            p, g = data['robot_medido'], data['meta']
            distance = math.hypot(g['x'] - p['x'], g['y'] - p['y'])
            angle = math.atan2(g['y'] - p['y'], g['x'] - p['x']) - p['yaw_rad']
            angle = math.atan2(math.sin(angle), math.cos(angle))
            assert abs(state[5] - distance/2.83) < 0.01
            assert abs(state[6] - angle/math.pi) < 0.02
            assert abs(data['velocidad_inicial']['v_m_s']) < 0.005
            assert abs(data['velocidad_inicial']['w_rad_s']) < 0.02
            results.append({'episodio': episode, 'robot_medido': p, 'meta': g,
                            'velocidad_inicial': data['velocidad_inicial'],
                            'inicio_sim_ns': data['inicio_sim_ns'], 'estado': state})
            if len(results) == 1:
                # El segundo reset debe detener un robot que venía moviéndose
                # y realinear una odometría distinta de cero.
                start = node.sim_ns
                command = Twist()
                command.linear.x, command.angular.z = 0.05, 0.2

                def mover():
                    node.cmd.publish(command)
                    return node.sim_ns - start >= 1_000_000_000

                node.esperar(mover, detalle='movimiento antes del segundo reset')
        a, b = results[0]['robot_medido'], results[2]['robot_medido']
        assert math.hypot(a['x'] - b['x'], a['y'] - b['y']) < 0.015
        assert results[0]['meta'] == results[2]['meta']
        assert results[0]['inicio_sim_ns'] < results[1]['inicio_sim_ns'] < results[2]['inicio_sim_ns']
        print(json.dumps({'reinicios': results, 'reproducibilidad_confirmada': True,
                          'estado_actualizado': True}, indent=2), flush=True)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
