"""Diseño reproducible Mamdani: tres entradas, dos salidas, 45 reglas."""
import csv
import json
from pathlib import Path


def variable(name, limits, mfs):
    return {'nombre': name, 'rango': limits, 'membresias': [
        {'nombre': n, 'tipo': 'trimf' if len(p)==3 else 'trapmf', 'parametros': p} for n,p in mfs]}


def main():
    project = Path(__file__).resolve().parents[1]
    root = project/'avance2/diseno'
    root.mkdir(parents=True, exist_ok=True)
    inputs = [
        variable('angulo', [-180,180], [('Der_grande',[-180,-180,-110,-60]), ('Der',[-110,-60,0]),
            ('Frente',[-25,0,25]), ('Izq',[0,60,110]), ('Izq_grande',[60,110,180,180])]),
        variable('frontal',[0,2],[('Muy_cerca',[0,0,.18,.30]), ('Cerca',[.20,.45,.75]), ('Lejos',[.5,.85,2,2])]),
        variable('lado',[-2,2],[('Der_libre',[-2,-2,-.22,-.06]), ('Similar',[-.18,0,.18]), ('Izq_libre',[.06,.22,2,2])])]
    outputs = [variable('omega',[-1.5,1.5],[('Der_fuerte',[-1.5,-1.5,-1.15,-.8]),
        ('Der_suave',[-1,-.55,0]), ('Recto',[-.1,0,.1]), ('Izq_suave',[0,.55,1]), ('Izq_fuerte',[.8,1.15,1.5,1.5])]),
        variable('velocidad',[0,.15],[('Minima',[0,0,.004,.012]), ('Lenta',[.02,.045,.07]),
            ('Media',[.04,.08,.12]), ('Rapida',[.10,.13,.15,.15])])]
    rules = []
    for angle in range(5):
        for front in range(3):
            for side in range(3):
                if front==2:
                    steering, speed = angle+1, (4 if angle==2 else 3 if angle in (1,3) else 2)
                elif front==1:
                    steering = (1 if side==0 else 5) if side!=1 else angle+1
                    speed = 2
                else:
                    steering = 5 if side==2 or (side==1 and angle>=2) else 1
                    speed = 1
                rules.append([angle+1,front+1,side+1,steering,speed,1,1])
    data = {'nombre':'kairo_difuso_v1','tipo':'mamdani','and':'min','or':'max','implicacion':'min',
        'agregacion':'max','defuzzificacion':'centroid','muestras_salida':1001,
        'entradas':inputs,'salidas':outputs,'reglas':rules,'supervisor_borde':False}
    config = project/'ros2_ws/src/kairo_control/config/difuso_v1.json'
    config.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    (root/'difuso_v1.json').write_bytes(config.read_bytes())
    tests = [[0,2,0],[-180,2,0],[180,2,0],[-60,.7,-.5],[60,.7,.5],
             [0,.12,.8],[0,.12,-.8],[0,.26,0],[15,.45,.12],[-15,.55,-.12]]
    (root/'entradas_paridad.json').write_text(json.dumps(tests)+'\n')
    with (root/'reglas_v1.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream)
        writer.writerow(['angulo','frontal','lado','omega','velocidad','peso','conector'])
        for rule in rules:
            writer.writerow([inputs[i]['membresias'][rule[i]-1]['nombre'] for i in range(3)]+
                [outputs[i]['membresias'][rule[i+3]-1]['nombre'] for i in range(2)]+rule[5:])
    print(config)


if __name__=='__main__':
    main()
