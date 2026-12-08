"""Protocolo inmutable para comparar dos políticas congeladas en Gazebo."""
import hashlib
import inspect
import json
from pathlib import Path
import sys
from kairo_control.monitor_episodios import MonitorEpisodios
from kairo_control.agente_dqn import AgenteDQN


def main():
    root, project = map(Path, sys.argv[1:3])
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    if 'self.world' not in inspect.getsource(MonitorEpisodios.muestra) or 'self.decide()' not in inspect.getsource(AgenteDQN.state_cb):
        raise RuntimeError('Se cargó código anterior al monitor real o a la sincronización')
    source = project/'ros2_ws/src/kairo_control/kairo_control'
    files = [source/f'{name}.py' for name in ('monitor_episodios','agente_dqn','estado','emulador_sensores','gestor_episodios','escenarios')]
    protocol = {'semilla': 4080, 'episodios_por_politica': 20, 'epsilon': 0.,
        'modo': 'ROS continuo; meta y trayectoria por pose real; colisión por LiDAR completo',
        'semilla_entrenamiento_candidata': 4060,
        'orden_lotes': ['original','candidata'],
        'sha256_modelo': sha(root/'modelo_evaluado.sdf'), 'sha256_mundo': sha(root/'mundo_evaluado.sdf'),
        'codigo_sha256': {f.name: sha(f) for f in files},
        'politicas': {role: sha(root/role/'politica_evaluada.npz') for role in ('original','candidata')},
        'regla': 'Cada resultado válido se cuenta una vez. Solo errores de infraestructura pueden reintentarse; no hay aprendizaje ni selección durante el lote.'}
    path = root/'protocolo.json'
    if path.exists():
        if json.loads(path.read_text()) != protocol:
            raise ValueError('Cambió el protocolo, los pesos o el código; usar un lote nuevo')
    else:
        path.write_text(json.dumps(protocol, indent=2)+'\n')
    print(json.dumps(protocol, indent=2))


if __name__ == '__main__':
    main()
