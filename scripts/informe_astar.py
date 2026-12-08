"""Audita el piloto A* y dibuja rutas planificadas frente a trayectorias reales."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle


def main():
    root, project = map(Path, sys.argv[1:3])
    protocol = json.loads((root/'protocolo.json').read_text())
    source = protocol['fuente_pose']
    if source not in ('ruedas', 'mundo_idealizado'):
        raise ValueError('Fuente de localización no reconocida')
    for name, digest in protocol['hashes'].items():
        if hashlib.sha256((project/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Cambió una entrada del piloto: {name}')
        snapshot = root/'fuentes'/name
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        if snapshot.exists() and hashlib.sha256(snapshot.read_bytes()).hexdigest() != digest:
            raise ValueError(f'La copia congelada no coincide: {name}')
        if not snapshot.exists():
            shutil.copyfile(project/name, snapshot)
    routes = json.loads((root/'rutas.json').read_text())
    if routes['planificador'] != 'plannerAStarGrid' or routes['seguidor'] != 'controllerPurePursuit':
        raise ValueError('No se usaron los componentes MATLAB declarados')
    n = protocol['episodios_por_modo']
    modes = protocol.get('modos_evaluados', ['perfecto', 'desactualizado'])
    ids, scenes, summaries, all_rows = set(), {}, {}, []
    fig, axes = plt.subplots(n, len(modes), figsize=(max(5,4.5*len(modes)), 4*n), constrained_layout=True, squeeze=False)
    for col, mode in enumerate(modes):
        data = json.loads((root/mode/'resumen.json').read_text())
        if data['estado'] != 'completo' or [r['episodio'] for r in data['episodios']] != list(range(1,n+1)):
            raise ValueError('Lote incompleto')
        traces = [json.loads(line) for line in (root/f'acciones_{mode}.jsonl').read_text().splitlines()]
        scenes[mode] = []
        for row in data['episodios']:
            uid = row['ejecucion_id']
            if uid in ids:
                raise ValueError('UUID duplicado')
            ids.add(uid)
            evidence = json.loads(Path(row['resultado_path']).read_text())
            if not evidence.get('fuente_pose_evaluacion', '').startswith('Gazebo PosePublisher'):
                raise ValueError('Monitor sin pose real')
            case = next(c for c in protocol['casos'] if c['modo'] == mode and c['episodio'] == row['episodio'])
            scene = evidence['configuracion']
            scenes[mode].append({k: scene[k] for k in ('robot', 'meta', 'obstaculos')})
            if scene['obstaculos'] != case['obstaculos_reales']:
                raise ValueError('Los obstáculos físicos no coinciden con el protocolo')
            samples = [s for s in traces if s['ejecucion_id'] == uid]
            if not samples or any(s['fuente_pose'] != source for s in samples):
                raise ValueError('Falta control o cambió la fuente de localización')
            path = next(r for r in routes['rutas'] if r['modo'] == mode and r['episodio'] == row['episodio'])
            points = np.asarray(path['puntos'], dtype=float)
            if path['estado'] == 'ruta':
                np.testing.assert_allclose(points[0], [scene['robot']['x'], scene['robot']['y']])
                np.testing.assert_allclose(points[-1], [scene['meta']['x'], scene['meta']['y']])
                # Comprueba la ruta contra el mapa usado, no contra el mapa real futuro.
                along = np.concatenate([a+(b-a)*np.linspace(0,1,11)[:,None] for a,b in zip(points, points[1:])])
                obstacles = np.array([[o['x'],o['y']] for o in case['obstaculos_mapa']])
                if np.min(np.linalg.norm(along[:,None,:]-obstacles[None,:,:], axis=2)) < .205-1e-6:
                    raise ValueError('La ruta invade el radio físico de seguridad del mapa')
            row = {**row, 'modo': mode,
                'pure_pursuit_ejecutado': path['estado']=='ruta',
                'transporte_y_calculo_wall_medio_ms': float(np.mean([s['transporte_y_calculo_wall_ms'] for s in samples])),
                'edad_scan_mando_max_s': max(s['edad_scan_al_mandar_s'] for s in samples)}
            all_rows.append(row)
            ax = axes[row['episodio']-1, col]
            for o in scene['obstaculos']:
                ax.add_patch(Circle((o['x'],o['y']), .075, color='gray', alpha=.6))
            if mode == 'desactualizado':
                for o in case['obstaculos_mapa']:
                    ax.add_patch(Circle((o['x'],o['y']), .23, fill=False, linestyle=':', color='orange'))
            if points.size:
                ax.plot(points[:,0], points[:,1], '--', label='Ruta A*')
            with Path(row['resultado_path']).with_name('trayectoria.csv').open() as stream:
                trajectory = list(csv.DictReader(stream))
            end_ns = evidence['inicio_evaluacion_sim_ns']+round(evidence['tiempo_simulado_s']*1e9)
            aligned = [s for s in samples if s['scan_ns'] <= end_ns]
            if not aligned:
                raise ValueError('No hay controles dentro de la ventana evaluada')
            last = max(aligned, key=lambda s: s['scan_ns'])
            real = min(trajectory, key=lambda p: abs(int(p['stamp_sim_ns'])-last['scan_ns']))
            row['error_localizacion_observada_final_m'] = float(np.hypot(last['pose'][0]-float(real['x_m']), last['pose'][1]-float(real['y_m'])))
            row['distancia_meta_observada_final_m'] = float(np.hypot(last['pose'][0]-scene['meta']['x'], last['pose'][1]-scene['meta']['y']))
            row['desfase_medicion_error_s'] = abs(int(real['stamp_sim_ns'])-last['scan_ns'])*1e-9
            ax.plot([float(p['x_m']) for p in trajectory], [float(p['y_m']) for p in trajectory], label='Pose real')
            ax.plot([s['pose'][0] for s in samples], [s['pose'][1] for s in samples],
                    color='#7a43b6', linewidth=1, label='Localización usada')
            ax.scatter([scene['robot']['x'],scene['meta']['x']], [scene['robot']['y'],scene['meta']['y']], c=['green','red'])
            ax.set(xlim=(-1,1), ylim=(-1,1), aspect='equal', title=f"{mode}, episodio {row['episodio']}: {row['resultado']}", xlabel='x (m)', ylabel='y (m)')
            ax.legend(fontsize=8)
            ax.grid(alpha=.2)
        rows = [r for r in all_rows if r['modo'] == mode]
        summaries[mode] = {'metas': sum(r['resultado']=='meta' for r in rows),
            'colisiones': sum(r['resultado']=='colision' for r in rows),
            'tiempos_agotados': sum(r['resultado']=='tiempo_agotado' for r in rows),
            'sin_ruta': sum(r['estado_plan']=='sin_ruta' for r in rows),
            'longitud_media_real_m': float(np.mean([r['longitud_trayectoria_m'] for r in rows])),
            'planificacion_media_ms': float(np.mean([r['tiempo_planificacion_ms'] for r in rows]))}
    if any(scenes[mode] != scenes[modes[0]] for mode in modes):
        raise ValueError('Los episodios físicos no coinciden entre modos')
    fig.savefig(root/'rutas_y_trayectorias.png', dpi=140)
    plt.close(fig)
    with (root/'episodios.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    result = {'resumen': summaries, 'uuid_unicos': len(ids), 'escenarios_pareados': True,
        'hashes_intactos': True, 'fuente_pose': source, 'piloto_no_prueba_final': True}
    (root/'auditoria.json').write_text(json.dumps(result, indent=2)+'\n')
    lines = ['# Piloto A* con MATLAB y Gazebo', '',
        f'plannerAStarGrid y controllerPurePursuit de MATLAB R2023a; {n*len(modes)} ejecuciones con fuente de pose: {source}.',
        'Rejilla de 5 cm; ocupación inflada por cilindro 0,075 + robot 0,13 + margen 0,025 m.',
        'Búsqueda en cuatro direcciones; seguimiento continuo a 0,12 m/s, |ω| ≤1,2 rad/s y lookahead 0,18 m.',
        'Se conserva ruido de pose de 0,005 m y 0,01 rad, añadido una sola vez.',
        ('Localización de ruedas alineada al inicio; sin pose real en el estado observado.' if source == 'ruedas' else
         'Diagnóstico con localización idealizada del mundo. No es odometría de encoders ni una solución validada para el robot real.'), '',
        '| Mapa | Metas | Colisiones | Tiempo agotado | Sin ruta en el mapa |', '|---|---:|---:|---:|---:|']
    for mode,s in summaries.items():
        lines.append(f"| {mode} | {s['metas']}/{n} | {s['colisiones']} | {s['tiempos_agotados']} | {s['sin_ruta']} |")
    lines += ['', 'En mapa desactualizado, el episodio k utiliza solo los obstáculos de k−1 de la misma semilla;',
        'el episodio 0 aporta el primer mapa y no se evalúa. La posición inicial y meta son las del episodio actual.',
        'Si el mapa antiguo bloquea el inicio o la meta, no se borran celdas: se informa sin ruta y se ordena cero movimiento.',
        'Ese fallo de planificación puede terminar por tiempo agotado y permanece en el denominador.', '',
        'MATLAB y ROS intercambian solicitudes/respuestas JSON con identificadores de episodio y solicitud.',
        'Las respuestas antiguas no se ejecutan; a más de 0,6 s de edad de scan se descartan y el watchdog ordena cero.',
        'El CSV separa tiempo de búsqueda/conversión de ruta, tiempo de Pure Pursuit por ciclo y transporte+cálculo de pared.',
        'La planificación excluye la construcción del mapa; el primer uso puede incluir coste de inicialización de MATLAB.',
        'Cuando no hay ruta se cronometra solo la rama de orden cero: Pure Pursuit no se invoca en esos ciclos.',
        'El monitor mide metas y trayectorias con pose real independiente; colisión por LiDAR al centro <0,13 m.', '',
        'El CSV compara la última pose observada por el seguidor con la pose real de timestamp más próximo.',
        'Incluye el desfase de ese emparejamiento; no supone que la odometría sea posición real.', '',
        'Esto es un piloto de tres escenarios ya observados (4070), no cumple todavía las diez pruebas por modo',
        'del avance ni las veinte por método de la comparación final. La semilla reservada 4090 no se utilizó.',
        'No es una comparación formal contra el DQN: A* recibe un mapa explícito y usa órdenes continuas.',
        'Los pesos DQN y la física permanecen iguales. Los parámetros no se reajustaron entre los casos.', '',
        'Referencias: [plannerAStarGrid](https://www.mathworks.com/help/nav/ref/plannerastargrid.html) y',
        '[controllerPurePursuit](https://www.mathworks.com/help/robotics/ref/controllerpurepursuit-system-object.html).', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
