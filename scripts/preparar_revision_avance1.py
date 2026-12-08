"""Separa los insumos del Avance 1 y registra la procedencia sin ejecutarlos."""
import csv,hashlib,io,json,shutil,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'avance1'
DESK=Path('C:/Users/Usuario/Desktop/Kairo')
PASTES=['59387ac9-fd8f-4614-aa76-25bd4414688c','74d3d316-881d-4bef-83f4-e195ec49b5fb',
 '841e95f1-baeb-4cff-983f-5444c992c68e','e747421e-9ddc-4a71-bda8-0c1ed89a5714',
 '6d43f3ee-ce9a-431f-b7c9-78b4734251c1','f9bad3e6-93ed-4ecf-a240-a349da44dabe',
 'aa9de1b2-0eac-42a1-9aa9-a17b4147eea5']
IMAGES={
 'rubrica_tareas.png':Path('C:/Users/Usuario/Pictures/Screenshots/Screenshot 2026-11-10 135708.png'),
 'rubrica_excelente.png':Path('C:/Users/Usuario/Pictures/Screenshots/Screenshot 2026-11-10 140904.png'),
 'astar_captura_1.png':Path('C:/Users/Usuario/AppData/Local/Temp/codex-clipboard-1fdda3d8-4070-4a53-a100-30e34f1cad3b.png'),
 'astar_captura_2.png':Path('C:/Users/Usuario/AppData/Local/Temp/codex-clipboard-fc2672cb-599b-4e7e-96a8-7b7bd8c608a6.png'),
 'astar_captura_3.png':Path('C:/Users/Usuario/AppData/Local/Temp/codex-clipboard-14ac065a-2a0e-4beb-ac60-490dad2a01d7.png'),
 'astar_captura_4.png':Path('C:/Users/Usuario/AppData/Local/Temp/codex-clipboard-44e766b4-ccb0-4b15-a5d2-d686c6c8871d.png')}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    for folder in ('insumos_astar','evidencias','revision'): (OUT/folder).mkdir(parents=True,exist_ok=True)
    source=DESK/'matlab.txt';text=source.read_text(encoding='utf-8-sig')
    shutil.copyfile(source,OUT/'insumos_astar/matlab_original.txt')
    shutil.copyfile(source,OUT/'insumos_astar/robot_companero.m')
    provenance=[]
    for name,path in IMAGES.items():
        shutil.copyfile(path,OUT/'evidencias'/name)
        provenance.append({'origen':str(path),'copia':f'evidencias/{name}','sha256':sha(path)})
    for item in PASTES:
        p=Path('C:/Users/Usuario/.codex/attachments')/item/'Texto pegado.txt'
        provenance.append({'origen':str(p),'sha256':sha(p),
            'texto_igual_a_matlab_txt':p.read_text(encoding='utf-8-sig')==text})
    provenance.append({'origen':str(source),'copia':'insumos_astar/matlab_original.txt','sha256':sha(source)})
    (OUT/'revision/procedencia.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    findings={}
    for key,needle in [('arena','L = 2.0'),('resolucion','res = 20'),('radio','radioRobot = 0.10'),
        ('sensores','angulosSensores ='),('planificador_propio','ruta = AStar('),('control_curvatura','w = 2*v*sin'),
        ('integracion','nuevaPose(1) ='),('tiempo_simulado','Tiempo(ep) = pasoFinal*dt')]:
        findings[key]=[{'linea':i,'texto':line.strip()} for i,line in enumerate(text.splitlines(),1) if needle in line]
    findings['llamadas_plannerAStarGrid']=len([l for l in text.splitlines() if 'plannerAStarGrid(' in l])
    findings['llamadas_binaryOccupancyMap']=len([l for l in text.splitlines() if 'binaryOccupancyMap(' in l])
    findings['exportacion_csv_en_codigo']=any(t in text for t in ('writematrix(','writetable(','csvwrite('))
    findings['ejecutado_durante_revision']=False
    (OUT/'revision/analisis_codigo_astar.json').write_text(json.dumps(findings,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    # Los ZIP se leen como datos: nunca se deserializan los .pt ni se ejecuta su Python.
    z=zipfile.ZipFile(DESK/'dqn_run1.zip')
    episodes=list(csv.DictReader(io.StringIO(z.read('dqn_run1/episodes.csv').decode('utf-8-sig'))))
    evaluations=list(csv.DictReader(io.StringIO(z.read('dqn_run1/eval.csv').decode('utf-8-sig'))))
    outside={'incluido_en_reporte_avance1':False,'motivo':'La rúbrica de las capturas no solicita entrenamiento DQN.',
        'episodios_csv':len(episodes),'registros_eval':len(evaluations),
        'maxima_tasa_en_eval_csv':max(float(r['success']) for r in evaluations),
        'ultima_tasa_eval_csv':float(evaluations[-1]['success']),
        'no_es_evaluacion_gazebo':True,'origen':'dqn_run1.zip recibido el 2026-11-10',
        'no_sustituye_historial_local_1500_episodios':True,
        'archivos_recibidos':[{ 'nombre':p.name,'sha256':sha(p)} for p in (DESK/'dqn_run1.zip',DESK/'entorno_gym.zip')]}
    (OUT/'revision/insumos_fuera_de_alcance.json').write_text(json.dumps(outside,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'carpeta':str(OUT),'pegados_textualmente_identicos':all(p.get('texto_igual_a_matlab_txt',True) for p in provenance),
        'capturas_copiadas':len(IMAGES),'simulaciones_ejecutadas':False},ensure_ascii=False))


if __name__=='__main__':main()
