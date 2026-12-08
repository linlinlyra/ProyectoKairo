"""Ejecuta el mismo protocolo ROS 2 para cada método y conserva cada episodio válido."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

INFRASTRUCTURE = ('avance3/evaluar.py', 'avance3/evaluar_wsl.sh')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('method')
    parser.add_argument('seed', type=int)
    parser.add_argument('episodes', type=int)
    parser.add_argument('--preparar', action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(args.project / 'scripts'))
    from kairo_control.escenarios import crear_escenario
    from kairo_control.gestor_episodios import GestorEpisodios, guardar_json
    from metricas_evaluacion import resumir

    folder = args.out / args.method
    control = args.project / 'ros2_ws/src/kairo_control'
    inputs = [
        *sorted((control / 'kairo_control').glob('*.py')),
        control / 'launch/kairo.launch.py',
        control / 'config/difuso_v1.json',
        args.project / 'modelos/dqn/politica.npz',
        args.project / 'modelos/kairo_burger_wsl/model.sdf',
        args.project / 'mundos/arena_2x2_wsl.sdf',
        args.project / 'scripts/kairo_bridge.yaml',
        args.project / 'matlab/servicio_astar.m',
    ]
    routes = {}
    if args.method.startswith('astar_'):
        exchange = args.out / 'astar'
        mode = args.method.removeprefix('astar_')
        astar_protocol = json.loads((exchange / 'protocolo.json').read_text())
        if (astar_protocol['semilla'], astar_protocol['episodios_por_modo']) != (args.seed, args.episodes):
            raise ValueError('La semilla y cantidad del planificador deben coincidir con la evaluación')
        route_file = exchange / 'rutas.json'
        routes = {r['episodio']: r for r in json.loads(route_file.read_text())['rutas'] if r['modo'] == mode}
        if set(routes) != set(range(1, args.episodes + 1)):
            raise ValueError('Faltan rutas de MATLAB para el lote')

    scenes = [crear_escenario(args.seed, episode) for episode in range(1, args.episodes + 1)]
    protocol = {
        'metodo': args.method,
        'semilla': args.seed,
        'fuente_pose': 'mundo_idealizado',
        'filtro_scan_aislado': True,
        'sigma_rango_m': .01,
        'sigma_pos_m': .005,
        'sigma_yaw_rad': .01,
        'periodo_s': .2,
        'epsilon_dqn': 0,
        'escenarios': scenes,
        'hashes': {str(path.relative_to(args.project)): hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in inputs},
        'hash_rutas': hashlib.sha256(route_file.read_bytes()).hexdigest() if routes else None,
    }
    protocol_path = folder / 'protocolo.json'
    if protocol_path.exists():
        frozen = json.loads(protocol_path.read_text())
        for name in INFRASTRUCTURE:
            frozen['hashes'].pop(name, None)
        if frozen != protocol:
            raise ValueError('Cambió el protocolo. Usar un directorio de resultados nuevo.')
    else:
        guardar_json(protocol_path, protocol)
    if args.preparar:
        infra_path = folder / 'infraestructura.json'
        versions = json.loads(infra_path.read_text()) if infra_path.exists() else []
        revision = {name: hashlib.sha256((args.project / name).read_bytes()).hexdigest()
                    for name in INFRASTRUCTURE}
        if revision not in versions:
            guardar_json(infra_path, [*versions, revision])
        return

    import rclpy
    from geometry_msgs.msg import Twist
    from std_msgs.msg import Bool

    progress = folder / 'progreso.json'
    old = json.loads(progress.read_text()) if progress.exists() else {}
    rows = old.get('episodios', [])
    incidents = old.get('incidencias', [])
    done = {row['episodio'] for row in rows}

    def save():
        guardar_json(progress, {'episodios': rows, 'incidencias': incidents,
                                'resumen': resumir(rows, args.episodes)})

    if len(done) == args.episodes:
        return
    rclpy.init()
    node = GestorEpisodios()
    try:
        for scene in scenes:
            episode = scene['episodio']
            if episode in done:
                continue
            uid = None
            print(f'{args.method} | episodio {episode}/{args.episodes}', flush=True)
            try:
                applied = node.aplicar(scene, folder / 'simulacion')
                uid = applied['ejecucion_id']
                result = folder / 'simulacion/evaluaciones' / args.method / uid / 'resultado.json'
                node.esperar(result.exists, timeout=900, detalle=f'fin de {args.method} episodio {episode}')
                evidence = json.loads(result.read_text())
                if evidence['semilla'] != args.seed or evidence['episodio'] != episode:
                    raise ValueError('El monitor devolvió otro escenario')
                if evidence['decisiones_con_tiempo'] < 1:
                    raise ValueError('El controlador no registró decisiones')
                evidence['resultado_path'] = result.relative_to(args.out).as_posix()
                if routes:
                    incident_file = exchange / f'incidencias_{mode}.jsonl'
                    if incident_file.exists() and any(json.loads(line)['ejecucion_id'] == uid
                                                     for line in incident_file.read_text().splitlines()):
                        raise RuntimeError('Error de comunicación con MATLAB durante el episodio')
                    route = routes[episode]
                    evidence.update({key: route[key] for key in ('episodio_mapa', 'tiempo_planificacion_ms',
                                                                  'longitud_planificada_m', 'estado')})
                resumir([*rows, evidence], args.episodes)
                rows.append(evidence)
                save()
                print(f'{evidence["resultado"]} | {evidence["tiempo_simulado_s"]:.2f} s', flush=True)
            except (RuntimeError, ValueError, OSError, KeyError) as error:
                incidents.append({'episodio': episode, 'ejecucion_id': uid, 'detalle': str(error)})
                save()
                raise
    finally:
        for _ in range(5):
            node.cmd.publish(Twist())
            node.enable.publish(Bool(data=False))
            node.drenar(.05)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
