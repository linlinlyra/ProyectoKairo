import json
from pathlib import Path
import sys
project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project/'ros2_ws/src/kairo_control'))
from kairo_control.escenarios import crear_escenario


def main():
    out=project/'avance2/evaluacion';out.mkdir(parents=True,exist_ok=True)
    rows=[]
    layouts=[('sin_obstaculos',[]),('obstaculo_frontal',[(0,0)]),
        ('pasillo',[(-.35,-.28),(-.35,.28),(0,-.28),(0,.28),(.35,-.28),(.35,.28)]),
        ('obstaculos_U',[(.25,-.2),(.25,0),(.25,.2),(-.05,.3),(-.35,.3),(-.15,-.3)])]
    for i,(name,positions) in enumerate(layouts,1001):
        scene=crear_escenario(4200,i)
        scene['robot'].update(x=-.7 if name!='obstaculos_U' else -.1,y=0.,yaw_rad=0.)
        scene['meta'].update(x=.7,y=0.)
        for j,o in enumerate(scene['obstaculos']):
            x,y=positions[j] if j<len(positions) else (3.+j*.25,3.)
            o.update(x=x,y=y)
        scene['caso']=name
        scene['verificacion']='Caso canónico Avance 2; cilindros no usados retirados fuera de la arena'
        rows.append({'nombre':name,'tipo':'canonico','escenario':scene})
    for i in range(1,21):
        rows.append({'nombre':f'aleatorio_{i:02d}','tipo':'aleatorio','escenario':crear_escenario(4200,i)})
    data={'semilla':4200,'fuente_pose':'mundo_idealizado','dt':.2,'max_pasos':300,'casos':rows,
        'atrapamiento':{'ventana_s':6,'mejora_minima_m':.03,'excursion_max_m':.30},
        'alcance':'24 escenarios pareados antes/después; desarrollo Avance 2, no prueba final DQN'}
    path=out/'casos.json'
    if path.exists() and json.loads(path.read_text())!=data:
        raise ValueError('No sobrescribir escenarios congelados diferentes')
    path.write_text(json.dumps(data,indent=2)+'\n')
    print(path)


if __name__=='__main__':main()
