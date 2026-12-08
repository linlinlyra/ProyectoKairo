"""Prueba funcional de una política entrenada en un episodio de Gazebo."""
import json
from pathlib import Path
import sys

import rclpy

from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios


def main():
    root, report = map(Path, sys.argv[1:3])
    rclpy.init()
    node = GestorEpisodios()
    try:
        seed = int(sys.argv[3]) if len(sys.argv) > 3 else 42
        data = node.aplicar(crear_escenario(seed, 1), root)
        target = root / 'evaluaciones/dqn_prueba' / data['ejecucion_id'] / 'resultado.json'
        node.esperar(target.exists, timeout=240, detalle='fin del episodio con política entrenada')
        result = json.loads(target.read_text())
        assert result['episodio_valido'], result
        assert result['decisiones_con_tiempo'] > 0, 'El agente no produjo decisiones'
        node.esperar(node.quieto, detalle='robot detenido al terminar')
        result['tipo_prueba'] = 'funcional: un episodio diagnóstico; no estima tasa de éxito'
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
        print(json.dumps({k: result[k] for k in ('resultado', 'pasos', 'tiempo_simulado_s',
                          'longitud_trayectoria_m', 'decisiones_con_tiempo',
                          'tiempo_decision_medio_ms')}, indent=2), flush=True)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
