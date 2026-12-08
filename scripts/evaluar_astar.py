"""Piloto de navegación A*, con resultado independiente del monitor de pose real."""
import json
from pathlib import Path
import sys
import time
import rclpy
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool
from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios, guardar_json


def main():
    root, mode = Path(sys.argv[1]), sys.argv[2]
    protocol = json.loads((root/'protocolo.json').read_text())
    folder = root/mode
    folder.mkdir(exist_ok=True)
    if (folder/'resumen.json').exists():
        raise FileExistsError('No repetir resultados terminados')
    routes = json.loads((root/'rutas.json').read_text())['rutas']
    rclpy.init()
    node = GestorEpisodios()
    rows = []
    try:
        for episode in range(1, protocol['episodios_por_modo']+1):
            scene = node.aplicar(crear_escenario(protocol['semilla'], episode), folder/'simulacion')
            uid = scene['ejecucion_id']
            result_path = folder/'simulacion/evaluaciones'/f'astar_{mode}'/uid/'resultado.json'
            heartbeat = [time.monotonic()]

            def finished():
                if (root/'error_servidor.json').exists():
                    raise RuntimeError('El servidor MATLAB informó un error; no contar como fallo de navegación')
                process_path = root/'servidor_proceso.json'
                if process_path.exists() and json.loads(process_path.read_text(encoding='utf-8-sig'))['exit_code'] != 0:
                    raise RuntimeError('El proceso MATLAB terminó con error; fallo de infraestructura')
                if time.monotonic()-heartbeat[0] >= 15:
                    print(json.dumps({'modo': mode, 'episodio': episode, 'reloj_ns': node.sim_ns}), flush=True)
                    heartbeat[0] = time.monotonic()
                return result_path.exists()

            node.esperar(finished, timeout=300, detalle=f'A* {mode} episodio {episode}')
            evidence = json.loads(result_path.read_text())
            if not evidence.get('episodio_valido') or evidence.get('decisiones_con_tiempo', 0) < 1:
                raise RuntimeError('Episodio inválido o controlador sin decisiones; revisar infraestructura')
            incident_path = root/f'incidencias_{mode}.jsonl'
            if incident_path.exists() and any(json.loads(line)['ejecucion_id'] == uid
                                             for line in incident_path.read_text().splitlines()):
                raise RuntimeError('Timeout de MATLAB en el episodio; conservar como incidencia de infraestructura')
            route = next(r for r in routes if r['modo'] == mode and r['episodio'] == episode)
            row = {k: evidence[k] for k in ('episodio', 'ejecucion_id', 'resultado', 'tiempo_simulado_s',
                'longitud_trayectoria_m', 'distancia_meta_m', 'decisiones_con_tiempo',
                'tiempo_decision_medio_ms', 'tiempo_decision_max_ms')}
            row.update({'resultado_path': str(result_path), 'estado_plan': route['estado'],
                'tiempo_planificacion_ms': route['tiempo_planificacion_ms'],
                'longitud_planificada_m': route['longitud_planificada_m'], 'episodio_mapa': route['episodio_mapa']})
            rows.append(row)
            guardar_json(folder/'progreso.json', {'modo': mode, 'episodios': rows})
            print(json.dumps(row), flush=True)
            node.esperar(node.quieto, timeout=30, detalle='detención entre episodios A*')
        guardar_json(folder/'resumen.json', {'modo': mode, 'estado': 'completo', 'episodios': rows})
    finally:
        for _ in range(5):
            node.cmd.publish(Twist())
            node.enable.publish(Bool(data=False))
            node.drenar(.05)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
