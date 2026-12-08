import copy
import csv
import fcntl
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool
from kairo_control.gestor_episodios import GestorEpisodios,guardar_json


def estancamientos(path,goal):
    with path.open() as stream: rows=list(csv.DictReader(stream))
    if not rows:return []
    t=np.array([float(r['tiempo_s']) for r in rows]);p=np.array([[float(r['x_m']),float(r['y_m'])] for r in rows])
    d=np.linalg.norm(p-np.array([goal['x'],goal['y']]),axis=1)
    intervals=[]
    for start in np.arange(0,max(0,t[-1]-6)+1e-6,1):
        indices=np.flatnonzero((t>=start)&(t<=start+6))
        if len(indices)<10 or t[indices[-1]]-t[indices[0]]<5.8:continue
        segment=p[indices];first=indices[0]
        if d[first]>.15 and d[first]-min(d[indices])<.03 and max(np.linalg.norm(segment-segment[0],axis=1))<.30:
            if intervals and start<=intervals[-1][1]: intervals[-1][1]=float(start+6)
            else:intervals.append([float(start),float(start+6)])
    return intervals


def main():
    root=Path(sys.argv[1]);cases_path=Path(sys.argv[2]);version=sys.argv[3]
    cases=json.loads(cases_path.read_text())
    rows=[];incidents=[]
    if (root/'progreso.json').exists():
        old=json.loads((root/'progreso.json').read_text()); rows=old['episodios'];incidents=old['incidencias']
    done={r['caso'] for r in rows}
    rclpy.init();node=GestorEpisodios();current=None
    def save(state,detail=None):
        guardar_json(root/'progreso.json',{'estado':state,'version':version,'episodios':rows,
            'completados':len(rows),'objetivo':len(cases['casos']),'caso_actual':current,
            'detalle':detail,'incidencias':incidents})
    try:
        for case in cases['casos']:
            current=case['nombre']
            if current in done:continue
            for attempt in range(1,3):
                uid=None;save('preparando')
                try:
                    applied=node.aplicar(copy.deepcopy(case['escenario']),root/'simulacion')
                    uid=applied['ejecucion_id']
                    path=root/'simulacion/evaluaciones'/f'difuso_{version}'/uid/'resultado.json'
                    heartbeat=[time.monotonic()]
                    def finished():
                        if time.monotonic()-heartbeat[0]>=15:
                            save('evaluando',f'reloj_sim_ns={node.sim_ns}');heartbeat[0]=time.monotonic()
                        return path.exists()
                    node.esperar(finished,timeout=300,detalle=f'fin de {current}')
                    result=json.loads(path.read_text())
                    if not result.get('episodio_valido') or result.get('decisiones_con_tiempo',0)<1:
                        raise RuntimeError('Monitor inválido o sin decisiones difusas')
                    intervals=estancamientos(path.with_name('trayectoria.csv'),applied['meta'])
                    row={k:result[k] for k in ('ejecucion_id','resultado','pasos','tiempo_simulado_s',
                        'longitud_trayectoria_m','distancia_meta_m','min_centro_m','decisiones_con_tiempo',
                        'tiempo_decision_medio_ms','tiempo_decision_max_ms')}
                    row.update({'caso':current,'tipo':case['tipo'],'episodio':applied['episodio'],
                        'atrapamiento':bool(intervals),'eventos_atrapamiento':len(intervals),
                        'tiempo_estancado_s':sum(b-a for a,b in intervals),'intervalos_estancamiento':intervals,
                        'resultado_path':str(path)})
                    rows.append(row);done.add(current);save('evaluando')
                    print(json.dumps(row),flush=True)
                    node.esperar(node.quieto,timeout=30,detalle='detención tras episodio')
                    break
                except (RuntimeError,OSError,ValueError,KeyError) as error:
                    incidents.append({'caso':current,'intento':attempt,'ejecucion_id':uid,'error':str(error)})
                    save('incidencia',str(error))
                    if current in done or attempt==2:raise
        save('completo')
        with (root/'episodios.csv').open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    except BaseException as error:
        save('interrumpido',str(error));raise
    finally:
        for _ in range(5):node.cmd.publish(Twist());node.enable.publish(Bool(data=False));node.drenar(.05)
        node.destroy_node();rclpy.shutdown()


if __name__=='__main__':
    root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
    with (root/'.lote.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);main()
