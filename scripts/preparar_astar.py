"""Casos de desarrollo pareados: mapa actual o mapa k-1 sin despejar celdas."""
import hashlib
import json
from pathlib import Path
import sys
from kairo_control.escenarios import crear_escenario


def cases(seed=4070, episodes=3):
    rows = []
    for mode in ('perfecto', 'desactualizado'):
        for episode in range(1, episodes+1):
            scene = crear_escenario(seed, episode)
            map_episode = episode if mode == 'perfecto' else episode-1
            rows.append({'modo': mode, 'episodio': episode, 'episodio_mapa': map_episode,
                'robot': scene['robot'], 'meta': scene['meta'], 'obstaculos_reales': scene['obstaculos'],
                'obstaculos_mapa': crear_escenario(seed, map_episode)['obstaculos']})
    return rows


def main():
    root, project = map(Path, sys.argv[1:3])
    source = sys.argv[3] if len(sys.argv) > 3 else 'ruedas'
    modes = sys.argv[4].split(',') if len(sys.argv) > 4 else ['perfecto', 'desactualizado']
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 4070
    episodes = int(sys.argv[6]) if len(sys.argv) > 6 else 3
    if episodes < 1:
        raise ValueError('Se requiere al menos un episodio')
    if source not in ('ruedas', 'mundo_idealizado'):
        raise ValueError('Fuente de pose no válida')
    if not modes or len(set(modes)) != len(modes) or any(m not in ('perfecto', 'desactualizado') for m in modes):
        raise ValueError('Modos de mapa no válidos')
    root.mkdir(parents=True, exist_ok=False)
    paths = [project/'modelos/kairo_burger_wsl/model.sdf', project/'mundos/arena_2x2_wsl.sdf',
             project/'modelos/dqn/politica.npz', project/'matlab/servicio_astar.m',
             project/'ros2_ws/src/kairo_control/kairo_control/agente_astar.py']
    data = {'semilla': seed, 'episodios_por_modo': episodes,
        'casos': [case for case in cases(seed, episodes) if case['modo'] in modes], 'modos_evaluados': modes,
        'resolucion_m': .05, 'radio_cilindro_m': .075, 'radio_robot_m': .13, 'margen_m': .025,
        'velocidad_pure_pursuit_m_s': .12, 'max_giro_rad_s': 1.2, 'lookahead_m': .18,
        'fuente_pose': source, 'sigma_pos_m': .005, 'sigma_yaw_rad': .01,
        'alcance': 'Evaluación pareada con mapas actuales y del episodio anterior.',
        'hashes': {str(p.relative_to(project)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    (root/'protocolo.json').write_text(json.dumps(data, indent=2)+'\n')
    print(root)


if __name__ == '__main__':
    main()
