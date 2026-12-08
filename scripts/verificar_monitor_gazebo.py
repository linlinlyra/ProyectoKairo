"""Meta, colisión y timeout en Gazebo real usando el monitor del launch."""
import json
from pathlib import Path
import sys

import rclpy
from geometry_msgs.msg import Twist

from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios


def main():
    root = Path(sys.argv[1])
    rclpy.init()
    node = GestorEpisodios()
    records = []

    def esperar_resultado(data, expected):
        target = root / 'evaluaciones/prueba_monitor' / data['ejecucion_id'] / 'resultado.json'
        node.esperar(target.exists, timeout=240, detalle=f'resultado {expected}')
        result = json.loads(target.read_text())
        assert result['resultado'] == expected, result
        assert result['episodio_valido']
        node.esperar(node.quieto, detalle='parada tras finalizar')
        records.append({'resultado': expected, 'pasos': result['pasos'],
                        'tiempo_simulado_s': result['tiempo_simulado_s'],
                        'min_centro_m': result['min_centro_m'],
                        'longitud_trayectoria_m': result['longitud_trayectoria_m']})
        return result

    try:
        meta = crear_escenario(42, 1)
        meta['meta'] = {'x': meta['robot']['x'], 'y': meta['robot']['y']}
        data = node.aplicar(meta, root)
        esperar_resultado(data, 'meta')
        # El accionamiento deshabilitado debe ignorar órdenes posteriores.
        start = node.sim_ns
        move = Twist()
        move.linear.x = 0.1

        def intentar_mover():
            node.cmd.publish(move)
            return node.sim_ns - start >= 500_000_000

        node.esperar(intentar_mover, detalle='verificación del bloqueo tras meta')
        assert abs(node.odom[-1][3]) < 0.005

        collision = crear_escenario(42, 2)
        collision['robot'].update(x=0.0, y=0.0, yaw_rad=0.0)
        collision['meta'] = {'x': 0.7, 'y': 0.7}
        positions = [(0.19, 0), (-0.6, -0.6), (0.6, -0.6), (-0.6, 0.6), (0.6, 0.6), (0, -0.7)]
        for obj, pos in zip(collision['obstaculos'], positions):
            obj['x'], obj['y'] = pos
        data = node.aplicar(collision, root)
        esperar_resultado(data, 'colision')

        timeout = crear_escenario(42, 3)
        timeout['robot'].update(x=0.0, y=0.0, yaw_rad=0.0)
        timeout['meta'] = {'x': 0.7, 'y': 0.1}
        for obj, pos in zip(timeout['obstaculos'],
                            [(-0.65, 0), (-0.6, -0.6), (0.6, -0.6), (-0.6, 0.6), (0.6, 0.6), (0, -0.7)]):
            obj['x'], obj['y'] = pos
        data = node.aplicar(timeout, root)
        result = esperar_resultado(data, 'tiempo_agotado')
        assert result['pasos'] == 300 and result['tiempo_simulado_s'] == 60.0
        print(json.dumps({'gazebo': records, 'bloqueo_tras_meta': True}, indent=2), flush=True)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
