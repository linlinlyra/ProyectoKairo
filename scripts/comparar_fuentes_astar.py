"""Comparación diagnóstica pareada: A* con ruedas y con localización idealizada."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    base, current, project = map(Path, sys.argv[1:4])
    protocols = [read(p/'protocolo.json') for p in (base, current)]
    if [p['fuente_pose'] for p in protocols] != ['ruedas', 'mundo_idealizado']:
        raise ValueError('Fuentes de pose inesperadas')
    for key in ('semilla', 'episodios_por_modo', 'casos', 'resolucion_m', 'radio_cilindro_m',
                'radio_robot_m', 'margen_m', 'velocidad_pure_pursuit_m_s', 'max_giro_rad_s',
                'lookahead_m', 'sigma_pos_m', 'sigma_yaw_rad', 'hashes'):
        if protocols[0][key] != protocols[1][key]:
            raise ValueError(f'Cambió otro parámetro o fuente: {key}')
    for name, digest in protocols[1]['hashes'].items():
        if hashlib.sha256((project/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Entrada modificada: {name}')
    for name in ('estado.py', 'gestor_episodios.py', 'monitor_episodios.py'):
        relative = Path('ros2_ws/src/kairo_control/kairo_control')/name
        if (base/'fuentes'/relative).read_bytes() != (project/relative).read_bytes():
            raise ValueError(f'Cambió el código de observación/episodio: {name}')
    datasets, routes, traces = [], [], []
    for root in (base, current):
        data = read(root/'perfecto/resumen.json')
        if data['estado'] != 'completo' or [r['episodio'] for r in data['episodios']] != [1,2,3]:
            raise ValueError('Faltan los tres episodios de mapa perfecto')
        if (root/'error_servidor.json').exists() or list(root.glob('incidencias_*.jsonl')):
            raise ValueError('La captura contiene incidencias de infraestructura')
        datasets.append(data['episodios'])
        routes.append([r for r in read(root/'rutas.json')['rutas'] if r['modo']=='perfecto'])
        traces.append([json.loads(line) for line in (root/'acciones_perfecto.jsonl').read_text().splitlines()])
    rows, ids = [], set()
    fig, axes = plt.subplots(3,2,figsize=(9,12),constrained_layout=True)
    labels = ['Ruedas', 'Localización idealizada']
    for index in range(3):
        a, b = (d[index] for d in datasets)
        np.testing.assert_array_equal(routes[0][index]['puntos'], routes[1][index]['puntos'])
        evidence = [read(Path(r['resultado_path'])) for r in (a,b)]
        for key in ('robot', 'meta', 'obstaculos'):
            if evidence[0]['configuracion'][key] != evidence[1]['configuracion'][key]:
                raise ValueError('Geometría física nominal distinta')
        rows.append({'episodio':index+1,'ruedas':a['resultado'],'idealizado':b['resultado'],
                     'tiempo_ruedas_s':a['tiempo_simulado_s'],'tiempo_idealizado_s':b['tiempo_simulado_s']})
        for column, result in enumerate((a,b)):
            uid = result['ejecucion_id']
            if uid in ids:
                raise ValueError('UUID repetido')
            ids.add(uid)
            samples = [t for t in traces[column] if t['ejecucion_id']==uid]
            if not samples or any(t['fuente_pose'] != protocols[column]['fuente_pose'] for t in samples):
                raise ValueError('Fuente activa incorrecta')
            scene = evidence[column]['configuracion']
            ax = axes[index,column]
            for o in scene['obstaculos']:
                ax.add_patch(Circle((o['x'],o['y']),.075,color='gray',alpha=.6))
            points = np.asarray(routes[column][index]['puntos'])
            ax.plot(points[:,0],points[:,1],'--',label='Ruta A*')
            with Path(result['resultado_path']).with_name('trayectoria.csv').open() as stream:
                trajectory = list(csv.DictReader(stream))
            ax.plot([float(p['x_m']) for p in trajectory],[float(p['y_m']) for p in trajectory],label='Pose real')
            ax.plot([t['pose'][0] for t in samples],[t['pose'][1] for t in samples],color='#7a43b6',linewidth=1,label='Localización usada')
            ax.scatter([scene['robot']['x'],scene['meta']['x']],[scene['robot']['y'],scene['meta']['y']],c=['green','red'])
            ax.set(xlim=(-1,1),ylim=(-1,1),aspect='equal',xlabel='x (m)',ylabel='y (m)',
                   title=f"{labels[column]} · episodio {index+1}: {result['resultado']}")
            ax.legend(fontsize=7)
            ax.grid(alpha=.2)
    fig.savefig(current/'comparacion_localizacion.png',dpi=140)
    plt.close(fig)
    goals = [sum(r['resultado']=='meta' for r in d) for d in datasets]
    result = {'semilla':4070,'episodios_por_fuente':3,'metas_ruedas':goals[0],
        'metas_idealizado':goals[1],'rutas_identicas':True,'escenarios_nominales_identicos':True,
        'misma_fisica_codigo_control_y_ruido':True,'uuid_distintos':len(ids),'episodios':rows,
        'pose_predeterminada_cambiada':False,'prueba_formal':False}
    (current/'comparacion_localizacion.json').write_text(json.dumps(result,indent=2)+'\n')
    lines = ['# Comparación de localización en A*', '',
        'Tres escenarios ya observados de mapa perfecto (4070), una ejecución por fuente.',
        'Se verificaron rutas idénticas, geometría nominal, código de control/observación, física y ruido iguales.',
        'La fuente de pose es ruedas en la referencia y mundo idealizado en el diagnóstico.', '',
        '| Episodio | Ruedas | Idealizado |', '|---:|---|---|']
    lines += [f"| {r['episodio']} | {r['ruedas']} | {r['idealizado']} |" for r in rows]
    lines += ['',f'Metas: ruedas {goals[0]}/3; idealizado {goals[1]}/3.', '',
        'El diagnóstico idealizado usa pose real del mundo con el mismo ruido añadido una vez.',
        'No representa encoders ni una solución demostrada para el robot real; no se cambió la fuente predeterminada.',
        'Los resultados no se suman a una tasa formal ni sustituyen diez o veinte escenarios nuevos.',
        'Las trayectorias pueden diferir; física y entrega de mensajes conservan variabilidad entre ejecuciones.',
        'Esta comparación ayuda a separar localización y seguimiento, pero tres casos no prueban una causa única.',
        'No se reajustó el seguidor entre casos ni se usó la semilla reservada 4090.', '']
    (current/'comparacion_localizacion.md').write_text('\n'.join(lines))
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
