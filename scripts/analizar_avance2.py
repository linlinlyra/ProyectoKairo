"""Auditoría y tablas del Avance 2; no modifica ni selecciona resultados."""
import csv,hashlib,json,math
from pathlib import Path
import sys
import importlib.metadata
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def evidence_path(project,value):
    text=str(value).replace('\\','/')
    return project/'avance2'/text.rsplit('/avance2/',1)[1] if '/avance2/' in text else Path(text)


def summary(rows):
    successes=[r for r in rows if r['resultado']=='meta']
    return {'n':len(rows),'metas':len(successes),'colisiones':sum(r['resultado']=='colision' for r in rows),
        'tiempos_agotados':sum(r['resultado']=='tiempo_agotado' for r in rows),
        'atrapamientos':sum(r['atrapamiento'] for r in rows),'tasa_exito':len(successes)/len(rows),
        'longitud_media_m':float(np.mean([r['longitud_trayectoria_m'] for r in rows])),
        'tiempo_medio_s':float(np.mean([r['tiempo_simulado_s'] for r in rows])),
        'calculo_medio_ms':float(np.mean([r['tiempo_decision_medio_ms'] for r in rows])),
        'longitud_media_exitos_m':float(np.mean([r['longitud_trayectoria_m'] for r in successes])) if successes else None}


def main():
    project=Path(sys.argv[1]);root=project/'avance2'
    runs=Path(sys.argv[2]) if len(sys.argv)>2 else root/'evaluacion'
    out=Path(sys.argv[3]) if len(sys.argv)>3 else root/'resultados'
    out.mkdir(parents=True,exist_ok=True)
    cases=read(root/'evaluacion/casos.json')['casos'];datasets={};ids=set();checks={};results={}
    for version in ('v1','v2'):
        folder=runs/f'{version}_validado';data=read(folder/'progreso.json')
        if data['estado']!='completo' or len(data['episodios'])!=24:
            raise ValueError('Faltan evaluaciones; no generar tablas finales incompletas')
        rows=data['episodios'];datasets[version]={r['caso']:r for r in rows}
        if set(datasets[version])!={c['nombre'] for c in cases}:raise ValueError('Casos diferentes')
        checks[f'{version}_modelo_identico']=sha(folder/'modelo_evaluado.sdf')==sha(project/'modelos/kairo_burger_wsl/model.sdf')
        checks[f'{version}_mundo_identico']=sha(folder/'mundo_evaluado.sdf')==sha(project/'mundos/arena_2x2_wsl.sdf')
        checks[f'{version}_casos_identicos']=sha(folder/'casos.json')==sha(root/'evaluacion/casos.json')
        checks[f'{version}_paridad']=read(root/f'diseno/verificacion_{version}.json')['cumple']
        verification=read(root/f'diseno/verificacion_{version}.json')
        checks[f'{version}_config_verificada']=sha(folder/'politica.json')==verification['sha256_config']
        checks[f'{version}_motor_verificado']=sha(folder/'politica_evaluada.py')==verification['sha256_motor_python']
        actions=[json.loads(line) for line in (folder/'simulacion/acciones_difuso.jsonl').read_text().splitlines()]
        for case in cases:
            row=datasets[version][case['nombre']];uid=row['ejecucion_id']
            if uid in ids:raise ValueError('UUID duplicado')
            ids.add(uid);evidence=read(evidence_path(project,row['resultado_path']))
            if not evidence.get('episodio_valido') or not evidence.get('filtro_retornos_aislados'):
                raise ValueError('Evaluación inválida o criterio de scan diferente')
            for key in ('robot','meta','obstaculos'):
                if evidence['configuracion'][key]!=case['escenario'][key]:raise ValueError('Geometría distinta')
            observed=[a for a in actions if a['ejecucion_id']==uid]
            if not observed or any(a['fuente_pose']!='mundo_idealizado' or not 0<=a['v']<=.15 or abs(a['w'])>1.5 for a in observed):
                raise ValueError('Control o localización inesperados')
        results[version]={group:summary([r for r in rows if group=='todos' or r['tipo']==('canonico' if group=='canonicos' else 'aleatorio')])
            for group in ('canonicos','aleatorios','todos')}
        results[version]['incidencias_infraestructura']=data['incidencias']
        results[version]['episodios_con_borde']=len({a['ejecucion_id'] for a in actions if a['modo']!='mamdani'})
    checks['monitor_identico']=sha(runs/'v1_validado/monitor_evaluado.py')==sha(runs/'v2_validado/monitor_evaluado.py')
    checks['motor_difuso_identico']=sha(runs/'v1_validado/politica_evaluada.py')==sha(runs/'v2_validado/politica_evaluada.py')
    checks['motor_actual_congelado']=sha(runs/'v2_validado/politica_evaluada.py')==sha(project/'ros2_ws/src/kairo_control/kairo_control/politica_difusa.py')
    checks['monitor_actual_congelado']=sha(runs/'v2_validado/monitor_evaluado.py')==sha(project/'ros2_ws/src/kairo_control/kairo_control/monitor_episodios.py')
    checks['48_uuid_unicos']=len(ids)==48
    checks['supervisor_matlab_python']=read(root/'diseno/verificacion_v2.json')['supervisor_modos_identicos']
    with (root/'neuronal/historial_1500.csv').open(encoding='utf-8-sig') as stream:neural=list(csv.DictReader(stream))
    checks['evidencia_dqn_300']=len(neural)>=300 and (root/'neuronal/curvas_0300.png').exists()
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    paired=[]
    for case in cases:
        a,b=(datasets[v][case['nombre']] for v in ('v1','v2'))
        paired.append({'caso':case['nombre'],'tipo':case['tipo'],'antes':a['resultado'],'despues':b['resultado'],
            'atrapamiento_antes':a['atrapamiento'],'atrapamiento_despues':b['atrapamiento'],
            'longitud_antes_m':a['longitud_trayectoria_m'],'longitud_despues_m':b['longitud_trayectoria_m'],
            'tiempo_antes_s':a['tiempo_simulado_s'],'tiempo_despues_s':b['tiempo_simulado_s'],
            'calculo_antes_ms':a['tiempo_decision_medio_ms'],'calculo_despues_ms':b['tiempo_decision_medio_ms']})
    with (out/'tabla_antes_despues.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(paired[0]));writer.writeheader();writer.writerows(paired)
    payload={'comprobaciones':checks,'todas_correctas':True,'resultados':results,'pares':paired,
        'criterio_atrapamiento':'Ventana de 6 s, mejora hacia meta menor de 0.03 m y excursión local menor de 0.30 m; ventanas solapadas fusionadas.',
        'fuente_pose':'mundo_idealizado con ruido; no encoder ni ensayo real','semilla':4200,
        'seleccion_prueba_independiente':False,'episodios_dqn_evidencia':len(neural)}
    (out/'resumen.json').write_text(json.dumps(payload,indent=2)+'\n')
    versions={p:importlib.metadata.version(p) for p in ('numpy','scipy','networkx','scikit-fuzzy','gymnasium','matplotlib')}
    (out/'versiones_python.json').write_text(json.dumps(versions,indent=2)+'\n')
    (root/'requirements_avance2.txt').write_text('\n'.join(f'{p}=={v}' for p,v in versions.items())+'\n')
    fig,axes=plt.subplots(1,2,figsize=(9,4),constrained_layout=True)
    for ax,group,title in zip(axes,('canonicos','aleatorios'),('Cuatro casos específicos','Veinte casos aleatorios')):
        bottom=np.zeros(2)
        for key,label,color in [('metas','Meta','#298b61'),('colisiones','Colisión','#d76b56'),('tiempos_agotados','Tiempo agotado','#d4a43d')]:
            values=np.array([results[v][group][key] for v in ('v1','v2')])
            ax.bar(['Inicial','Rediseño'],values,bottom=bottom,color=color,label=label);bottom+=values
        ax.set(title=title,ylabel='Episodios',ylim=(0,bottom[0]+1));ax.set_yticks(range(0,int(bottom[0])+1,1 if group=='canonicos' else 5))
        ax.legend(fontsize=8,loc='upper right')
    fig.savefig(out/'resultados_antes_despues.png',dpi=160);plt.close(fig)
    names={'sin_obstaculos':'Sin obstáculos','obstaculo_frontal':'Obstáculo frontal','pasillo':'Pasillo','obstaculos_U':'Obstáculos en U'}
    fig,axes=plt.subplots(4,2,figsize=(9,14),constrained_layout=True)
    for index,case in enumerate(cases[:4]):
        for column,version in enumerate(('v1','v2')):
            row=datasets[version][case['nombre']];epath=evidence_path(project,row['resultado_path']);evidence=read(epath);scene=evidence['configuracion'];ax=axes[index,column]
            for o in scene['obstaculos']:
                if abs(o['x'])<1.1 and abs(o['y'])<1.1:ax.add_patch(Circle((o['x'],o['y']),.075,color='gray',alpha=.65))
            with epath.with_name('trayectoria.csv').open() as stream:trace=list(csv.DictReader(stream))
            ax.plot([float(p['x_m']) for p in trace],[float(p['y_m']) for p in trace],color='#2779ad' if version=='v1' else '#26915d')
            ax.scatter([scene['robot']['x'],scene['meta']['x']],[scene['robot']['y'],scene['meta']['y']],c=['green','red'])
            ax.set(xlim=(-1,1),ylim=(-1,1),aspect='equal',xlabel='x (m)',ylabel='y (m)',title=f"{names[case['nombre']]} · {version}: {row['resultado']}")
            ax.grid(alpha=.2)
    fig.savefig(out/'trayectorias_canonicas.png',dpi=150);plt.close(fig)
    # Figura de membresías, incluida la forma de ambas salidas.
    import skfuzzy as fuzz
    config=read(project/'ros2_ws/src/kairo_control/config/difuso_v2.json')
    fig,axes=plt.subplots(2,3,figsize=(12,6),constrained_layout=True)
    for ax,var in zip(axes.flat,config['entradas']+config['salidas']):
        x=np.linspace(*var['rango'],1001)
        for m in var['membresias']:ax.plot(x,getattr(fuzz,m['tipo'])(x,m['parametros']),label=m['nombre'])
        ax.set(title=var['nombre'],ylim=(-.02,1.05),ylabel='Pertenencia');ax.legend(fontsize=7);ax.grid(alpha=.15)
    axes.flat[-1].axis('off');axes.flat[-1].text(.05,.5,'Mamdani · min / max\nCentroide · 1001 muestras\n45 reglas · triángulos y trapecios',fontsize=12)
    fig.savefig(out/'membresias.png',dpi=160);plt.close(fig)
    rewards=np.array([float(r['recompensa']) for r in neural[:300]])
    fig,ax=plt.subplots(figsize=(3.5,1.65),constrained_layout=True)
    ax.plot(np.arange(1,301),rewards,color='#a2b3bf',alpha=.7,linewidth=.6)
    ax.plot(np.arange(50,301),np.convolve(rewards,np.ones(50)/50,mode='valid'),color='#17678a',linewidth=1.3)
    ax.set(xlabel='Episodio',ylabel='Recompensa',title='DQN: primeros 300 episodios')
    ax.tick_params(labelsize=7)
    for item in (ax.title,ax.xaxis.label,ax.yaxis.label):item.set_fontsize(8)
    ax.grid(alpha=.2);fig.savefig(out/'dqn_recompensa_300.png',dpi=180);plt.close(fig)
    lines=['# Evaluación del Avance 2','', 'Dos versiones, los mismos 24 escenarios y 48 UUID distintos. Semilla 4200.',
        'Localización simulada idealizada con ruido; mismo robot, física y validación de scan.','',
        '| Versión | Grupo | Metas | Colisiones | Timeout | Casos con estancamiento | Longitud media (m) | Tiempo medio (s) | Cálculo medio (ms) |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for version in ('v1','v2'):
        for group in ('canonicos','aleatorios','todos'):
            s=results[version][group]
            lines.append(f"| {version} | {group} | {s['metas']}/{s['n']} | {s['colisiones']} | {s['tiempos_agotados']} | {s['atrapamientos']} | {s['longitud_media_m']:.3f} | {s['tiempo_medio_s']:.3f} | {s['calculo_medio_ms']:.3f} |")
    lines+=['','Longitudes y tiempos incluyen todos los resultados, no solo éxitos. Estancamiento es un indicador temporal,',
        'no prueba inequívoca de un mínimo local: un rodeo lento también puede activarlo. La evaluación real de pose',
        'es independiente del ruido de observación. El rediseño se basó en la captura preliminar y reutiliza los casos;',
        'por tanto es un ciclo de desarrollo, no una prueba independiente ni una demostración del 70 % final del DQN.',
        'El supervisor de borde añade memoria de las mismas tres entradas y está separado del Mamdani exportado.',
        'La captura preliminar v1 no se incluye. La validación del retorno aislado es igual en los dos lotes oficiales.', '']
    (out/'informe_evaluacion.md').write_text('\n'.join(lines))
    print(json.dumps({'todas_correctas':True,'resultados':results},indent=2))


if __name__=='__main__':main()
