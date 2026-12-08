"""Demostración reproducible offline a partir de las 48 ejecuciones medidas."""
import csv,json
from pathlib import Path
import sys


def host(project,path):
    value=str(path)
    if '/avance2/' in value:return project/'avance2'/value.rsplit('/avance2/',1)[1]
    return Path(value.replace('/mnt/c/','C:/',1)) if sys.platform=='win32' else Path(value)


def main():
    project=Path(sys.argv[1]);out=project/'avance2/entrega';out.mkdir(exist_ok=True)
    cases={}
    for version in ('v1','v2'):
        root=project/f'avance2/evaluacion/{version}_validado'
        data=json.loads((root/'progreso.json').read_text())
        if data['estado']!='completo':raise ValueError('La demostración requiere datos terminados')
        controls=[json.loads(line) for line in (root/'simulacion/acciones_difuso.jsonl').read_text().splitlines()]
        for row in data['episodios']:
            path=host(project,row['resultado_path']);evidence=json.loads(path.read_text());scene=evidence['configuracion']
            with path.with_name('trayectoria.csv').open() as stream:trace=list(csv.DictReader(stream))
            poses=[[round(float(p[k]),5) for k in ('tiempo_s','x_m','y_m','yaw_rad')] for p in trace]
            actions=[[(a['scan_ns']-evidence['inicio_evaluacion_sim_ns'])*1e-9,round(a['v'],5),round(a['w'],5),a['modo']]
                for a in controls if a['ejecucion_id']==row['ejecucion_id']]
            cases.setdefault(row['caso'],{})[version]={'poses':poses,'actions':actions,
                'obstacles':[[o['x'],o['y']] for o in scene['obstaculos'] if abs(o['x'])<1.1 and abs(o['y'])<1.1],
                'start':[scene['robot']['x'],scene['robot']['y']],'goal':[scene['meta']['x'],scene['meta']['y']],
                'outcome':row['resultado'],'duration':row['tiempo_simulado_s'],'trap':row['atrapamiento']}
    html=HTML.replace('__DATA__',json.dumps(cases,separators=(',',':')))
    (out/'demostracion.html').write_text(html,encoding='utf-8')
    print(out/'demostracion.html')


HTML='''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kairo · Demostración Avance 2</title><style>
*{box-sizing:border-box}body{margin:0;font:16px system-ui;background:#f2f5f7;color:#172b3a}main{max-width:1200px;margin:auto;padding:24px}h1{font-size:27px;margin:0 0 8px}p{line-height:1.45}header,section{background:white;border:1px solid #dbe3e8;border-radius:12px;padding:20px;margin-bottom:16px}.controls{display:flex;gap:12px;align-items:center;flex-wrap:wrap}button,select,input{font:inherit}button,select{padding:9px;border-radius:7px;border:1px solid #a9bbc5;background:white}button{cursor:pointer}button.primary{background:#17678a;color:white;border:0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}canvas{width:100%;background:white}h2{font-size:19px;margin:0 0 8px}.status{font-variant-numeric:tabular-nums;min-height:42px}.muted{font-size:14px;color:#506575}input[type=range]{flex:1;min-width:200px}@media(max-width:750px){.grid{grid-template-columns:1fr}main{padding:12px}}
</style><main><header><h1>Navegación reactiva con control difuso</h1><p>Reproducción 2D de trayectorias medidas en Gazebo. Compara la versión inicial y el rediseño sobre los mismos 24 casos. No es una captura de pantalla de Gazebo.</p>
<div class="controls"><label>Caso <select id="case"></select></label><button class="primary" id="play">Reproducir</button><button id="restart">Reiniciar</button><label>Velocidad <select id="speed"><option value="1">1×</option><option value="4" selected>4×</option><option value="10">10×</option></select></label><span id="time"></span></div><div class="controls"><input id="seek" type="range" min="0" max="60" step=".05" value="0"></div></header>
<div class="grid"><section><h2>Inicial · Mamdani</h2><div class="status" id="status1"></div><canvas id="before" width="600" height="600"></canvas></section><section><h2>Rediseño · Mamdani y memoria de borde</h2><div class="status" id="status2"></div><canvas id="after" width="600" height="600"></canvas></section></div>
<section class="muted">Semilla 4200. Localización idealizada con ruido de 0,005 m y 0,01 rad; observaciones de distancia con ruido de 0,01 m. Círculos grises: cilindros reales de la escena; círculo del robot: radio de seguridad de 0,13 m. Rojo: meta, verde: inicio. La marca de estancamiento es un indicador temporal, no una prueba inequívoca de mínimo local. El rediseño conserva las tres entradas del Mamdani y añade memoria temporal. Consulte el reporte y los CSV para los resultados completos.</section></main>
<script>const DATA=__DATA__;const select=document.querySelector('#case'),seek=document.querySelector('#seek'),play=document.querySelector('#play');let t=0,running=false,last=0;const names={sin_obstaculos:'Sin obstáculos',obstaculo_frontal:'Obstáculo frontal',pasillo:'Pasillo',obstaculos_U:'Obstáculos en U'},outcomes={meta:'Meta',colision:'Colisión',tiempo_agotado:'Tiempo agotado'};for(const key of Object.keys(DATA)){const o=document.createElement('option');o.value=key;o.textContent=names[key]||key.replace('_',' ');select.append(o)}select.value='obstaculo_frontal';
const X=x=>300+x*250,Y=y=>300-y*250;function at(a,time){let lo=0,hi=a.length-1;while(lo<hi){const m=Math.ceil((lo+hi)/2);if(a[m][0]<=time)lo=m;else hi=m-1}return a[lo]}
function draw(canvasId,statusId,version,color){const d=DATA[select.value][version],ctx=document.querySelector(canvasId).getContext('2d'),end=Math.min(t,d.duration),pose=at(d.poses,end);ctx.clearRect(0,0,600,600);ctx.strokeStyle='#dae3e9';ctx.lineWidth=1;for(let q=-1;q<=1;q+=.25){ctx.beginPath();ctx.moveTo(X(q),Y(-1));ctx.lineTo(X(q),Y(1));ctx.stroke();ctx.beginPath();ctx.moveTo(X(-1),Y(q));ctx.lineTo(X(1),Y(q));ctx.stroke()}ctx.strokeStyle='#455d6c';ctx.lineWidth=3;ctx.strokeRect(50,50,500,500);for(const [x,y]of d.obstacles){ctx.fillStyle='#8d999f';ctx.beginPath();ctx.arc(X(x),Y(y),.075*250,0,Math.PI*2);ctx.fill()}for(const [p,c] of [[d.start,'#24965b'],[d.goal,'#d75845']]){ctx.fillStyle=c;ctx.beginPath();ctx.arc(X(p[0]),Y(p[1]),9,0,Math.PI*2);ctx.fill()}ctx.strokeStyle=color;ctx.lineWidth=3;ctx.beginPath();for(const p of d.poses){if(p[0]>end)break;ctx.lineTo(X(p[1]),Y(p[2]))}ctx.stroke();ctx.fillStyle=color+'50';ctx.strokeStyle=color;ctx.beginPath();ctx.arc(X(pose[1]),Y(pose[2]),.13*250,0,2*Math.PI);ctx.fill();ctx.stroke();ctx.beginPath();ctx.moveTo(X(pose[1]),Y(pose[2]));ctx.lineTo(X(pose[1]+.16*Math.cos(pose[3])),Y(pose[2]+.16*Math.sin(pose[3])));ctx.stroke();const a=at(d.actions,end);document.querySelector(statusId).textContent=(t>=d.duration?outcomes[d.outcome]:'En ejecución')+' · v='+a[1].toFixed(3)+' m/s · ω='+a[2].toFixed(2)+' rad/s · '+a[3]+(t>=d.duration&&d.trap?' · indicador de estancamiento':'')}
function render(){const d=DATA[select.value];seek.max=Math.max(d.v1.duration,d.v2.duration);seek.value=t;document.querySelector('#time').textContent=t.toFixed(1)+' s simulados';draw('#before','#status1','v1','#2779ad');draw('#after','#status2','v2','#26915d')}
play.onclick=()=>{running=!running;play.textContent=running?'Pausar':'Reproducir';if(t>=Number(seek.max))t=0};document.querySelector('#restart').onclick=()=>{t=0;render()};select.onchange=()=>{t=0;render()};seek.oninput=()=>{t=Number(seek.value);render()};function frame(now){if(running&&last){t+=Math.min((now-last)/1000,.1)*Number(document.querySelector('#speed').value);if(t>=Number(seek.max)){t=Number(seek.max);running=false;play.textContent='Reproducir'}render()}last=now;requestAnimationFrame(frame)}render();requestAnimationFrame(frame);</script></html>'''


if __name__=='__main__':main()
