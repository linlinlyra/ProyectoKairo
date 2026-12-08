import csv
import json
from pathlib import Path
project=Path(__file__).resolve().parents[1]
config=project/'ros2_ws/src/kairo_control/config'
data=json.loads((config/'difuso_v1.json').read_text())
data['nombre']='kairo_difuso_v2';data['supervisor_borde']=True
changes=[]
for i,rule in enumerate(data['reglas'],1):
    if rule[1]==1 and rule[2]==2 and rule[3]!=5:
        changes.append({'regla':i,'omega_antes':rule[3],'omega_despues':5});rule[3]=5
data['redisenio']={'motivo':'El caso con obstáculo frontal agotó 60 s con estancamiento en v1.',
    'cambios_reglas':changes,'memoria':'Hasta 8 s de las mismas tres entradas y salida angular.',
    'borde':'Tras oscilación/estancamiento, fijar lado y seguir diferencia lateral hasta salida o 20 s.',
    'supervisor_lee_pose_real_adicional':False,'usa_distancia_meta_para_decidir':False}
(config/'difuso_v2.json').write_text(json.dumps(data,indent=2)+'\n')
root=project/'avance2/diseno';(root/'difuso_v2.json').write_bytes((config/'difuso_v2.json').read_bytes())
with (root/'reglas_v2.csv').open('w',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(['angulo','frontal','lado','omega','velocidad','peso','conector']);writer.writerows(data['reglas'])
sequence=[[round(i*.2,4),90 if i<=60 else 0,.23 if i<=60 else 1,.12 if i<=60 else 0] for i in range(91)]
(root/'secuencia_supervisor.json').write_text(json.dumps(sequence)+'\n')
(root/'cambios_redisenio.json').write_text(json.dumps(data['redisenio'],indent=2)+'\n')
print(json.dumps(data['redisenio'],indent=2))
