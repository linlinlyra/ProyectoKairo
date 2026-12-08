"""Reporte Avance 1 separado: dos páginas y contenido editable, sin resultados inventados."""
from pathlib import Path
import math
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import reportlab
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'avance1'
W,H=A4;M=36;WIDTH=W-2*M
NAVY=colors.HexColor('#163c51');TEAL=colors.HexColor('#147f7b');INK=colors.HexColor('#203440')
GRAY=colors.HexColor('#506575');AMBER=colors.HexColor('#956016')
fonts=Path(reportlab.__file__).parent/'fonts'
for name,file in [('Kairo','Vera.ttf'),('KairoBold','VeraBd.ttf'),('KairoItalic','VeraIt.ttf'),('KairoBoldItalic','VeraBI.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(fonts/file)))
pdfmetrics.registerFontFamily('Kairo',normal='Kairo',bold='KairoBold',italic='KairoItalic',boldItalic='KairoBoldItalic')
STYLES={
 'body':ParagraphStyle('body',fontName='Kairo',fontSize=9,leading=11.7,textColor=INK),
 'small':ParagraphStyle('small',fontName='Kairo',fontSize=7.8,leading=9.8,textColor=GRAY),
 'cell':ParagraphStyle('cell',fontName='Kairo',fontSize=8,leading=10.2,textColor=INK),
 'header':ParagraphStyle('header',fontName='KairoBold',fontSize=8,leading=10.2,textColor=colors.white),
 'head':ParagraphStyle('head',fontName='KairoBold',fontSize=10.5,leading=13,textColor=NAVY),
 'note':ParagraphStyle('note',fontName='KairoBold',fontSize=8.2,leading=10.7,textColor=AMBER)}

OBJECTIVE='Desarrollar una base de navegación para TurtleBot3 Burger que integre percepción, planificación A* y seguimiento de rutas. Se documentan el mundo y los sensores existentes, los ensayos aportados por el equipo y la adecuación pendiente a la rúbrica recibida.'
SCOPE='Estado: revisión técnica, no entrega completamente conforme. La rúbrica recibida pide ≥4×4 m y tres sectores; el documento original y la base actual corresponden a 2×2 m y cinco sectores [1,2]. Debe confirmarse la versión con el docente.'
ANALYSIS='La percepción solicitada combina tres distancias, odometría y cámara. La actuación usa velocidad lineal v y angular omega, positiva hacia la izquierda. El código A* recibido fija v base=0,12 m/s y |omega|≤1,5 rad/s; no son límites físicos certificados. La rúbrica solicita radio de seguridad/inflado de 0,21 m, mientras ese código usa 0,10 m. Ruido de rango, deriva odométrica, deslizamiento y obstáculos no mapeados pueden separar la ruta prevista del movimiento real.'
PARADIGMS=[
 ['Enfoque / qué resuelve','Ventaja','Limitación','Uso en el sistema'],
 ['Simbólico: A* busca una ruta en un mapa.','Ruta interpretable; usa ocupación y costos.','Depende de mapa, inflado y localización correctos.','Planificación global entre posiciones u órdenes.'],
 ['Difuso: reglas reactivas sobre rangos y orientación.','Trata cercanía y giro con transiciones graduales.','Puede oscilar o quedar en mínimos locales.','Reacción local y regulación de avance/giro.'],
 ['Conexionista: aprende una relación percepción-decisión.','Puede aprender patrones visuales o políticas.','Necesita datos, validación y control de generalización.','Reconocimiento de estaciones; aprendizaje posterior.']]
HYBRID='La solución propuesta es híbrida: A* aporta la ruta global, las reglas reactivas atienden obstáculos locales y un reconocedor identifica estaciones. Un supervisor selecciona o detiene la actuación. Esta justificación describe la arquitectura prevista; no afirma que todos los módulos ya estén conectados.'
DATA_PLAN='Plan propuesto: cuatro estaciones con paneles/marcadores distintos, al menos 150 imágenes por estación (600 en total). Combinar tres distancias (0,3; 0,9; 1,5 m), cinco ángulos (-30°, -15°, 0°, 15°, 30°) y diez capturas por combinación. Variar sesión e iluminación; registrar estación, distancia, ángulo y fecha. Dividir entrenamiento/validación/prueba por sesión para evitar imágenes casi iguales en conjuntos distintos. La captura todavía no está acreditada.'
STATUS=[
 ['Tarea','Estado','Evidencia disponible','Adecuación o evidencia pendiente'],
 ['1.1','Documentado','Percepción, actuación, límites e incertidumbre en este reporte.','Unificar radio de seguridad y parámetros con la configuración que se evaluará.'],
 ['1.2','Documentado','Tabla de enfoques y justificación de una solución híbrida.','Acordar con el equipo los módulos que ejecutará cada enfoque.'],
 ['1.3','No coincide','Arena Gazebo de 2×2 m con cilindros; /scan, /odom y /cmd_vel integrados.','≥4×4 m; ≥3 pasillos de ≥1 m; cuatro estaciones; teleoperación y cámara/odom en RViz2.'],
 ['1.4','Parcial','Nodo Range: mínimo por sector de 15°, alcance 2 m; launch con sigma=0,01 m.','Cambiar cinco centros (+70,+35,0,-35,-70°) por tres (0°,±45°); verificar con topic echo.'],
 ['1.5','Parcial','Compañero: rejilla 0,05 m, A* propio, inflado 0,10 m, gráficas y 20 ensayos reportados.','binaryOccupancyMap + plannerAStarGrid; inflado 0,21 m; ≥3 órdenes con celdas, cómputo y CSV.'],
 ['1.6','No acreditado','Compañero: cinemática MATLAB y control de curvatura. Base local: Pure Pursuit vía JSON.','Nodo seguidor_ruta: leer CSV, orientación proporcional y ≥1 orden completada en Gazebo sin obstáculos.'],
 ['1.7','Propuesta','Diagrama y plan de 150 imágenes por estación documentados.','Verificar nombres/conexiones reales; no presentar la captura como ya realizada.'],
 ['Entrega','Parcial','Reporte de dos páginas y código/capturas originales separados.','Repositorio ejecutable conforme, README/launch, carpetas solicitadas y tag avance1.']]
RESULTS='Las capturas del compañero reportan 10/10 metas y 0 colisiones con mapa perfecto, y 9/10 metas y 1 colisión con un obstáculo oculto. Son resultados de su simulación cinemática MATLAB, no una medición de navegación en Gazebo, y no se reprodujeron en esta revisión [3]. Su columna Tiempo es pasos×dt: tiempo simulado de recorrido, no tiempo computacional del planificador.'
LIMITS='El archivo recibido no llama a binaryOccupancyMap ni plannerAStarGrid, no exporta rutas CSV y simula cinco rayos individuales. Su ley omega=2·v·sin(error)/distancia es de curvatura, no el control proporcional de orientación solicitado. La implementación local con APIs oficiales también usa 2×2 m y transporte JSON; no sustituye la prueba del seguidor CSV. Los dos experimentos no deben mezclarse.'
NEXT='Próximos pasos: confirmar la especificación; preparar una configuración separada ≥4×4 m con cámara y estaciones; adaptar los tres sectores; planificar ≥3 órdenes con inflado 0,21 m y métricas; demostrar el seguidor proporcional; guardar evidencias y cerrar el repositorio con tag avance1. No se modificaron la arena ni los datos congelados del Avance 2.'
SOURCES='[1] Dos capturas de rúbrica recibidas el 10/11/2026 (evidencias/rubrica_*.png). [2] Documento original Proyecto 5, sección 4; fuentes locales de mundo, emulador y bridge ROS. [3] matlab_original.txt y cuatro capturas A* del compañero; procedencia y revisión estática en revision/. La revisión no ejecutó nuevamente MATLAB ni Gazebo.'


def p(c,text,x,y,width=WIDTH,style='body',gap=6):
    para=Paragraph(text,STYLES[style]);_,h=para.wrap(width,1200)
    if y-h<43:raise RuntimeError(f'Desborde: {text[:65]} (y={y-h:.1f})')
    para.drawOn(c,x,y-h);return y-h-gap


def table(c,rows,widths,y):
    data=[[Paragraph(str(value),STYLES['header' if i==0 else 'cell']) for value in row] for i,row in enumerate(rows)]
    t=Table(data,colWidths=widths)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#eef4f6')]),
        ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
        ('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),
        ('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#c0d0d7'))]))
    _,h=t.wrap(WIDTH,1500)
    if y-h<43:raise RuntimeError('Tabla fuera de página')
    t.drawOn(c,M,y-h);return y-h-7


def arrow(c,x1,y1,x2,y2):
    c.setStrokeColor(GRAY);c.setLineWidth(.7);c.line(x1,y1,x2,y2)
    a=math.atan2(y2-y1,x2-x1);s=4
    path=c.beginPath();path.moveTo(x2,y2);path.lineTo(x2-s*math.cos(a-.45),y2-s*math.sin(a-.45))
    path.lineTo(x2-s*math.cos(a+.45),y2-s*math.sin(a+.45));path.close();c.setFillColor(GRAY);c.drawPath(path,fill=1,stroke=0)


def diagram(c,y):
    bw=140;bh=29;xs=[M,M+(WIDTH-bw)/2,W-M-bw]
    nodes=[(0,0,'MATLAB A*'),(1,0,'seguidor_ruta (CSV, P)'),(2,0,'Gazebo'),
        (0,1,'supervisor'),(1,1,'difuso'),(2,1,'emulador_sensores'),(1,2,'reconocedor')]
    def label(text,x,yy):
        c.setFont('Kairo',6.8);c.setFillColor(GRAY);c.drawCentredString(x,yy,text)
    for col,row,text in nodes:
        x=xs[col];top=y-row*58
        c.setFillColor(colors.HexColor('#f5f8fa'));c.setStrokeColor(TEAL)
        c.setDash(3,2);c.roundRect(x,top-bh,bw,bh,4,fill=1,stroke=1);c.setDash()
        c.setFillColor(INK);c.setFont('Kairo',7.4);c.drawCentredString(x+bw/2,top-18,text)
    arrow(c,xs[0]+bw+1,y-14,xs[1]-1,y-14);label('ruta.csv',(xs[0]+bw+xs[1])/2,y-9)
    arrow(c,xs[1]+bw+1,y-10,xs[2]-1,y-10);label('/cmd_vel',(xs[1]+bw+xs[2])/2,y-5)
    arrow(c,xs[2]-1,y-23,xs[1]+bw+1,y-23);label('/odom',(xs[1]+bw+xs[2])/2,y-36)
    arrow(c,xs[2]+bw/2,y-bh-1,xs[2]+bw/2,y-57);label('/scan',xs[2]+bw/2+22,y-47)
    arrow(c,xs[2]-1,y-72,xs[1]+bw+1,y-72);label('Range x3',(xs[1]+bw+xs[2])/2,y-66)
    arrow(c,xs[1]-1,y-72,xs[0]+bw+1,y-72);label('v, omega',(xs[0]+bw+xs[1])/2,y-66)
    c.setStrokeColor(GRAY);c.setLineWidth(.7)
    c.line(xs[0]+bw/2,y-58,xs[0]+bw/2,y-43)
    c.line(xs[0]+bw/2,y-43,xs[1]+25,y-43)
    arrow(c,xs[1]+25,y-43,xs[1]+25,y-bh-1);label('selección / parada',xs[1]-28,y-37)
    outer=W-M+8
    c.setStrokeColor(GRAY);c.setLineWidth(.7)
    c.line(xs[2]+bw,y-15,outer,y-15);c.line(outer,y-15,outer,y-130)
    arrow(c,outer,y-130,xs[1]+bw+1,y-130);label('/camera/image_raw',(outer+xs[1]+bw)/2,y-122)
    c.line(xs[1],y-130,xs[0]+bw/2,y-130)
    arrow(c,xs[0]+bw/2,y-130,xs[0]+bw/2,y-88);label('clase / confianza',xs[0]+bw/2+49,y-121)
    return p(c,'Propuesta de adecuación (trazo discontinuo): el supervisor arbitra seguidor/difuso y autoriza /cmd_vel; solo una fuente de mando actúa a la vez. No se acredita aquí la integración de cámara, reconocedor y supervisor.',M,y-155,style='small',gap=8)


def footer(c,page):
    c.setStrokeColor(colors.HexColor('#c0d0d7'));c.line(M,33,W-M,33)
    c.setFont('Kairo',7);c.setFillColor(GRAY)
    c.drawString(M,22,'Proyecto Kairo | Avance 1 | Revisión documental - 10 de noviembre de 2026')
    c.drawRightString(W-M,22,f'{page} / 2')


def main():
    OUT.mkdir(exist_ok=True);pdf=OUT/'Reporte_Avance1.pdf'
    c=canvas.Canvas(str(pdf),pagesize=A4);c.setTitle('Kairo - Avance 1: reporte técnico y adecuación pendiente');c.setAuthor('Proyecto Kairo')
    c.setFillColor(NAVY);c.setFont('KairoBold',18);c.drawString(M,H-45,'Avance 1 | Navegación de Kairo')
    c.setFont('Kairo',9);c.setFillColor(GRAY);c.drawString(M,H-62,'Base implementada, análisis y adecuación pendiente a la rúbrica recibida')
    y=p(c,'<b>Objetivo.</b> '+OBJECTIVE,M,H-80)
    y=p(c,SCOPE,M,y,style='note',gap=9)
    y=p(c,'1. Análisis del problema',M,y,style='head');y=p(c,ANALYSIS,M,y)
    y=p(c,'2. Comparación de enfoques de IA',M,y,style='head')
    y=table(c,PARADIGMS,[146,112,132,WIDTH-390],y);y=p(c,HYBRID,M,y)
    y=p(c,'3. Arquitectura de nodos y tópicos',M,y,style='head');y=diagram(c,y)
    y=p(c,'4. Plan de datos de las estaciones',M,y,style='head');y=p(c,DATA_PLAN,M,y)
    footer(c,1);c.showPage()
    c.setFillColor(NAVY);c.setFont('KairoBold',17);c.drawString(M,H-45,'Evidencia, resultados y pendientes')
    y=p(c,'5. Estado frente a las tareas de la rúbrica',M,H-65,style='head')
    y=table(c,STATUS,[45,71,184,WIDTH-300],y)
    y=p(c,'6. Resultados A* aportados por el compañero',M,y,style='head');y=p(c,RESULTS,M,y)
    y=p(c,'7. Problemas identificados y próximos pasos',M,y,style='head');y=p(c,LIMITS,M,y);y=p(c,NEXT,M,y)
    y=p(c,'Fuentes y alcance de la verificación',M,y,style='head');y=p(c,SOURCES,M,y,style='small')
    footer(c,2);c.save()
    if len(PdfReader(pdf).pages)!=2:raise AssertionError('El reporte debe tener dos páginas')
    preview=OUT/'revision/pdf';preview.mkdir(parents=True,exist_ok=True)
    doc=pdfium.PdfDocument(str(pdf))
    for i in range(len(doc)):doc[i].render(scale=1.6).to_pil().save(preview/f'pagina_{i+1}.png')
    lines=['# Avance 1 | Navegación de Kairo','', 'Reporte técnico. 10 de noviembre de 2026.','', '**Objetivo.** '+OBJECTIVE,'',SCOPE,'',
        '## 1. Análisis del problema','',ANALYSIS,'','## 2. Comparación de enfoques de IA','',
        '| Enfoque / qué resuelve | Ventaja | Limitación | Uso en el sistema |','|---|---|---|---|']
    lines+=['| '+' | '.join(row)+' |' for row in PARADIGMS[1:]]
    lines+=['',HYBRID,'','## 3. Arquitectura propuesta','',
        '```mermaid','flowchart LR','  A[MATLAB A*] -->|ruta.csv| F[seguidor_ruta]',
        '  O[/odom] --> F','  F -->|/cmd_vel| G[Gazebo]',
        '  G -->|/scan| E[emulador_sensores: adaptar a 3 sectores]',
        '  E -->|Range x3| D[difuso]','  G -->|/camera/image_raw| R[reconocedor]',
        '  R --> S[supervisor]','  S --> F','  S --> D','  D -->|/cmd_vel| G','```','',
        'Propuesta de adecuación, no diagrama de una integración completa ya demostrada. Solo un controlador publica /cmd_vel.','',
        '## 4. Plan de datos','',DATA_PLAN,'','## 5. Estado frente a la rúbrica','',
        '| Tarea | Estado | Evidencia disponible | Adecuación pendiente |','|---|---|---|---|']
    lines+=['| '+' | '.join(row)+' |' for row in STATUS[1:]]
    lines+=['','## 6. Resultados A* aportados','',RESULTS,'','## 7. Problemas y próximos pasos','',LIMITS,'',NEXT,'',
        '## Fuentes','',SOURCES,'']
    (OUT/'Reporte_Avance1.md').write_text('\n'.join(lines),encoding='utf-8')
    print(pdf)


if __name__=='__main__':main()
