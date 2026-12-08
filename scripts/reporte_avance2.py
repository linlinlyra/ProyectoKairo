"""Reporte técnico de dos páginas, solo con resultados auditados terminados."""
import json
from pathlib import Path
import sys
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import reportlab
from pypdf import PdfReader
import pypdfium2 as pdfium


NAVY=colors.HexColor('#153a50');TEAL=colors.HexColor('#087f7c');GRAY=colors.HexColor('#52616b')
fontroot=Path(reportlab.__file__).parent/'fonts'
for name,file in [('Kairo','Vera.ttf'),('KairoBold','VeraBd.ttf'),('KairoItalic','VeraIt.ttf'),('KairoBoldItalic','VeraBI.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(fontroot/file)))
pdfmetrics.registerFontFamily('Kairo',normal='Kairo',bold='KairoBold',italic='KairoItalic',boldItalic='KairoBoldItalic')
W,H=A4;M=36;CW=(W-2*M-18)/2
styles={
 'body':ParagraphStyle('body',fontName='Kairo',fontSize=9,leading=11.7,textColor=colors.HexColor('#152b38'),spaceAfter=5),
 'small':ParagraphStyle('small',fontName='Kairo',fontSize=7.6,leading=9.4,textColor=GRAY),
 'head':ParagraphStyle('head',fontName='KairoBold',fontSize=11.2,leading=14,textColor=NAVY),
}


def para(c,text,x,y,width,style='body',gap=5):
    p=Paragraph(text,styles[style]);_,height=p.wrap(width,1000)
    if y-height<43:raise RuntimeError(f'Desborde de reporte: {text[:55]}')
    p.drawOn(c,x,y-height);return y-height-gap


def table(c,data,widths,x,y,font=8):
    t=Table(data,colWidths=widths,hAlign='LEFT')
    t.setStyle(TableStyle([('FONTNAME',(0,0),(-1,0),'KairoBold'),('FONTNAME',(0,1),(-1,-1),'Kairo'),
        ('FONTSIZE',(0,0),(-1,-1),font),('BACKGROUND',(0,0),(-1,0),NAVY),('TEXTCOLOR',(0,0),(-1,0),colors.white),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#eef4f6')]),
        ('VALIGN',(0,0),(-1,-1),'MIDDLE'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
        ('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#bfcfd8'))]))
    _,height=t.wrap(sum(widths),1000)
    if y-height<43:raise RuntimeError('Tabla fuera de página')
    t.drawOn(c,x,y-height);return y-height-8


def footer(c,page):
    c.setStrokeColor(colors.HexColor('#bed0d9'));c.line(M,32,W-M,32)
    c.setFont('Kairo',7.5);c.setFillColor(GRAY)
    c.drawString(M,20,'Proyecto Kairo | Avance 2 | Evidencia y fuentes en el repositorio adjunto')
    c.drawRightString(W-M,20,f'{page} / 2')


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    project=Path(sys.argv[1]);root=project/'avance2';data=read(root/'resultados/resumen.json')
    if not data['todas_correctas']:raise ValueError('No hay auditoría aprobada')
    before,after=(data['resultados'][v] for v in ('v1','v2'))
    parity=read(root/'diseno/verificacion_v2.json');config=read(root/'diseno/difuso_v2.json')
    out=root/'entrega';out.mkdir(exist_ok=True);path=out/'Avance2_Kairo.pdf'
    c=canvas.Canvas(str(path),pagesize=A4);c.setTitle('Avance 2 — Controlador difuso de navegación reactiva')
    c.setAuthor('Proyecto Kairo')
    c.setFillColor(NAVY);c.setFont('KairoBold',19);c.drawString(M,H-47,'Navegación reactiva con control difuso')
    c.setFont('Kairo',9);c.setFillColor(GRAY);c.drawString(M,H-65,'Avance 2 · MATLAB, scikit-fuzzy y ROS 2 / Gazebo · 8 de noviembre de 2026')
    y=H-84
    y=para(c,'Se diseñó un controlador Mamdani de tres entradas y dos salidas, se verificó su réplica Python y se evaluaron '
        'dos versiones en los mismos 24 casos. El rediseño conserva la estructura Mamdani y añade memoria de borde para reducir '
        'oscilaciones ante bloqueos. Los resultados se obtienen de ejecuciones reales del simulador, no de trayectorias ideales.',M,y,W-2*M)
    top=y-8;x1=M;x2=M+CW+18
    y1=para(c,'1. Diseño del sistema',x1,top,CW,'head')
    y1=para(c,'La arena interior mide 2 × 2 m. Se usan cinco sectores de distancia y el ángulo a la meta. Las tres entradas '
        'del Mamdani son: <b>ángulo</b> a la meta (−180 a 180°), <b>frontal</b> = min(r1, r2, r3) (0 a 2 m) y '
        '<b>lado libre</b> = min(r0, r1) − min(r3, r4) (−2 a 2 m). Un lado positivo indica más espacio a la izquierda.',x1,y1,CW)
    mfrows=[['Variable','Conjuntos'],['Ángulo','Der. grande, Der., Frente, Izq., Izq. grande'],
        ['Frontal','Muy cerca, Cerca, Lejos'],['Lado libre','Der. libre, Similar, Izq. libre'],
        ['Giro','Der./Izq. fuerte y suave; Recto'],['Velocidad','Mínima, Lenta, Media, Rápida']]
    mfrows=[mfrows[0]]+[[Paragraph(v,styles['small']) for v in row] for row in mfrows[1:]]
    y1=table(c,mfrows,[66,CW-66],x1,y1,8)
    y1=para(c,'Se definen <b>45 reglas</b> (5 × 3 × 3) y 20 funciones de membresía triangulares o trapezoidales, '
        'compatibles con una futura implementación eFLL. Se usan AND e implicación por mínimo, agregación por máximo y '
        'defuzzificación por centroide con 1001 muestras [1,2]. Las salidas son giro de −1,5 a 1,5 rad/s y avance de 0 a 0,15 m/s.',x1,y1,CW)
    y1=para(c,'Ejemplos: <i>Lejos</i> favorece orientar el giro a la meta; <i>Muy cerca</i> favorece el lado libre y avance mínimo. '
        'La versión inicial podía invertir el giro al cambiar el ángulo de meta frente a un obstáculo. El rediseño fija '
        'la preferencia izquierda cuando ambos lados son similares y el frente está muy cerca (reglas 2 y 11).',x1,y1,CW)
    y1=para(c,'Los archivos <b>kairo_difuso_v1.fis</b> y <b>kairo_difuso_v2.fis</b> se generaron y evaluaron en MATLAB; '
        'pueden abrirse en Fuzzy Logic Designer. Los parámetros numéricos y las 45 reglas completas están en JSON, CSV y FIS.',x1,y1,CW)
    y2=para(c,'2. Implementación y rediseño',x2,top,CW,'head')
    y2=para(c,'El nodo <b>controlador_difuso</b> publica en /cmd_vel una decisión por estado nuevo, con periodo nominal '
        'de 0,2 s. La réplica usa membresías y centroide de scikit-fuzzy con agregación explícita. Se descartan datos '
        'antiguos y un watchdog ordena cero al faltar entradas. El gestor pausa el controlador antes de mover entidades.',x2,y2,CW)
    y2=para(c,'El supervisor de la versión 2 guarda hasta 8 s de <b>las mismas tres entradas y del giro</b>. Ante '
        'oscilación o bloqueo persistente desde 6 s, fija el lado y sigue el borde hasta salida o 20 s. No recibe pose '
        'real adicional ni distancia a la meta. La memoria se reinicia en cada episodio; se entrega su réplica MATLAB.',x2,y2,CW)
    y2=para(c,'El agente Gym emplea la misma política y elige la acción más cercana de las cinco del DQN, minimizando '
        '<b>(delta v / 0,15)² + (delta giro / 1,5)²</b>. Se implementaron también los modos ROS continuo y discretizado.',x2,y2,CW)
    y2=para(c,'3. Verificación MATLAB/Python',x2,y2,CW,'head')
    y2=para(c,f'En diez entradas fijadas se midió error máximo de <b>{parity["error_w_max"]:.5f} rad/s</b> y '
        f'<b>{parity["error_v_max"]:.6f} m/s</b>. Son {100*parity["error_w_max"]/3:.3f} % y '
        f'{100*parity["error_v_max"]/.15:.3f} % del rango, inferiores al 2 % exigido. Se comprobaron además '
        '1375 combinaciones en Python, 45 combinaciones de reglas entre ambos lenguajes, el agente Gym y 91 pasos del '
        'supervisor, con modos temporales idénticos en MATLAB/Python.',x2,y2,CW)
    y2=para(c,'4. Adelanto neuronal obligatorio',x2,y2,CW,'head')
    y2=para(c,'El DQN ya fue entrenado durante <b>1500 episodios</b> en el entorno rápido. Se adjuntan el historial original, '
        'la curva de los primeros 300 y los pesos seleccionados por validación. Esto cumple el adelanto requerido; '
        'no demuestra todavía el objetivo de éxito del DQN en Gazebo.',x2,y2,CW)
    c.drawImage(ImageReader(str(root/'resultados/dqn_recompensa_300.png')),x2,y2-116,width=CW,height=116,preserveAspectRatio=True,anchor='n')
    if y2-116<43:raise RuntimeError('Curva neuronal fuera de página')
    footer(c,1);c.showPage()
    c.setFillColor(NAVY);c.setFont('KairoBold',17);c.drawString(M,H-46,'Evaluación y ciclo de rediseño')
    y=H-66
    y=para(c,'Se ejecutaron <b>48 episodios</b>: cuatro casos específicos (sin obstáculos, obstáculo frontal, pasillo y U) '
        'más veinte aleatorios de semilla <b>4200</b>, antes y después. Se mantuvieron geometría, física, ruido y criterio '
        'de medición. La localización es <b>simulada idealizada con ruido</b> (0,005 m y 0,01 rad), declarada para aislar '
        'el control de la deriva de ruedas; no representa un ensayo de encoders ni del robot real.',M,y,W-2*M)
    y=para(c,'Meta: distancia real menor de 0,15 m. Colisión: mínimo del escaneo completo validado al centro menor de '
        '0,13 m. Límite: 300 pasos / 60 s. Se rechaza un retorno aislado menor de 0,25 m solo si sus dos vecinos finitos '
        'lo superan por más de 0,08 m; esto corrige una anomalía observada de 0,149 m entre vecinos de 0,329 y 0,331 m. '
        'La misma validación se usó en ambos lotes; 27 pruebas de código aprobaron.',M,y,W-2*M)
    rows=[['Grupo / versión','n','Meta','Col.','Agot.','Est.','L (m)','T (s)','Dec. (ms)']]
    for version,values in [('v1',before),('v2',after)]:
        for group,label in [('canonicos','Específicos'),('aleatorios','Aleatorios'),('todos','Total')]:
            s=values[group];rows.append([f'{label} / {version}',s['n'],s['metas'],s['colisiones'],s['tiempos_agotados'],s['atrapamientos'],
                f'{s["longitud_media_m"]:.2f}',f'{s["tiempo_medio_s"]:.1f}',f'{s["calculo_medio_ms"]:.2f}'])
    widths=[150,28,40,40,40,40,60,60,W-2*M-458]
    y=table(c,rows,widths,M,y,8)
    y=para(c,'L y T son medias de todos los episodios, incluidos fallos. Est.: casos con un intervalo de 6 s sin '
        'mejorar al menos 3 cm hacia la meta y con excursión local menor de 0,30 m. Es un indicador de estancamiento; '
        'puede activarse durante un rodeo lento, incluso si después se alcanza la meta.',M,y,W-2*M,'small')
    y=para(c,'Resultados y limitaciones',M,y,W-2*M,'head')
    s1,s2=before['aleatorios'],after['aleatorios'];delta=s2['metas']-s1['metas']
    y=para(c,f'En los veinte aleatorios, la versión inicial logró <b>{s1["metas"]}/20</b> metas y el rediseño '
        f'<b>{s2["metas"]}/20</b> ({delta:+d} metas). Los casos con estancamiento fueron {s1["atrapamientos"]} y '
        f'{s2["atrapamientos"]}. La tabla completa por escenario conserva resultados desfavorables y las incidencias de '
        'infraestructura por separado; hay 48 UUID distintos y no se repitieron fallos válidos buscando un resultado favorable. '
        'El total bajó de 15/24 a 14/24; se conserva v1 como referencia y v2 como propuesta experimental.',M,y,W-2*M)
    canonical=[p for p in data['pares'] if p['tipo']=='canonico']
    labels={'sin_obstaculos':'Sin obstáculos','obstaculo_frontal':'Obstáculo frontal','pasillo':'Pasillo','obstaculos_U':'U'}
    outcomes={'meta':'Meta','colision':'Colisión','tiempo_agotado':'Tiempo agotado'}
    cr=[['Caso específico','Inicial','Rediseño']]+[[labels[p['caso']],outcomes[p['antes']],outcomes[p['despues']]] for p in canonical]
    y=table(c,cr,[W-2*M-250,125,125],M,y,8.5)
    y=para(c,'Una U ilustra el mínimo local: atraer hacia la meta y alejarse de obstáculos no proporciona la estructura '
        'global del mapa. La memoria de borde intenta mantener una decisión de rodeo, pero no garantiza salir de toda '
        'geometría ni compensa por completo la dinámica de giro. Este ciclo reutiliza casos conocidos para rediseñar, '
        'por lo que no es una prueba independiente. La comparación final de A*, difuso y DQN queda fuera de este avance.',M,y,W-2*M)
    y=para(c,'Reproducción y referencias',M,y,W-2*M,'head')
    y=para(c,'El repositorio adjunto incluye FIS, reglas, fuentes MATLAB/Python, pruebas, trazas, CSV y demostracion.html '
        '(reproducción 2D de datos medidos). La guía incluye la ejecución en Gazebo. La evidencia neuronal se encuentra '
        'en avance2/neuronal; no se usó la semilla final reservada 4090.',M,y,W-2*M,'small')
    y=para(c,'[1] MathWorks, <i>Fuzzy Logic Toolbox: mamfis, evalfis y writeFIS</i>, documentación oficial. '
        '[2] Proyecto scikit-fuzzy, <i>API de membresías y defuzzificación por centroide</i>. '
        '[3] Documento del proyecto, <i>Proyecto 5: Navegación A*, difuso y DQN</i>, sección 5, requisitos del Avance 2.',M,y,W-2*M,'small')
    footer(c,2);c.save()
    reader=PdfReader(path)
    if len(reader.pages)!=2:raise AssertionError('El reporte no tiene dos páginas')
    preview=out/'revision_pdf';preview.mkdir(exist_ok=True)
    doc=pdfium.PdfDocument(str(path))
    for i in range(len(doc)):
        doc[i].render(scale=1.5).to_pil().save(preview/f'pagina_{i+1}.png')
    print(path)


if __name__=='__main__':main()
