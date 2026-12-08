"""Dos reinicios con el agente activo. Prueba de integración, no de desempeño."""
from pathlib import Path
import json
import sys

import rclpy
from std_srvs.srv import Trigger

from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios


def main():
    root = Path(sys.argv[1])
    rclpy.init()
    node = GestorEpisodios()
    try:
        records = []
        for episode in (1, 2):
            data = crear_escenario(42, episode)
            data['robot'].update(x=0., y=0., yaw_rad=0.)
            data['meta'] = {'x': .7, 'y': .1}
            for obstacle, pos in zip(data['obstaculos'],
                                     [(-.65, 0.), (-.6, -.6), (.6, -.6), (-.6, .6), (.6, .6), (0., -.7)]):
                obstacle['x'], obstacle['y'] = pos
            applied = node.aplicar(data, root)
            node.esperar(lambda: node.odom and node.odom[-1][3] > .02,
                         timeout=30, detalle='movimiento por la política de prueba')
            records.append({'episodio': episode, 'velocidad_m_s': node.odom[-1][3],
                            'ejecucion_id': applied['ejecucion_id']})
        pause = node.create_client(Trigger, '/kairo/dqn/pausar')
        assert pause.wait_for_service(timeout_sec=3)
        node.llamar(pause, Trigger.Request())
        node.esperar(node.quieto, detalle='parada final del agente')
        print(json.dumps({'reinicios_con_agente': records, 'parada_confirmada': True}, indent=2), flush=True)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
