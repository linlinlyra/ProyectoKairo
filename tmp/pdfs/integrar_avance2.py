from pathlib import Path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from pypdf import PdfReader,PdfWriter
from PIL import Image as PIL
root=Path('C:/ProyectoKairo');tmp=root/'tmp/pdfs';out=root/'output/pdf/Avance2_Kairo_integrado.pdf'
s=getSampleStyleSheet();s.add(ParagraphStyle(name='B',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=10,textColor=colors.HexColor('#25354b')));s.add(ParagraphStyle(name='C',parent=s['B'],fontSize=9,leading=12,spaceBefore=7));s['Heading1'].fontSize=18;s['Heading1'].leading=22;s['Heading1'].textColor=colors.HexColor('#193c50');s['Heading2'].fontSize=12;s['Heading2'].textColor=colors.HexColor('#2169a5')
story=[]
def p(t):story.append(Paragraph(t,s['B']))
def h(t):story.append(Paragraph(t,s['Heading2']))
def title(t):story.append(Paragraph(t,s['Heading1']));story.append(Spacer(1,7))
def table(rows):
 st=ParagraphStyle(name='cell',fontName='Helvetica',fontSize=9,leading=12)
 data=[[Paragraph(x,st) for x in row] for row in rows];t=Table(data,colWidths=[115,380]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#edf4f7')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),9),('LINEBELOW',(0,0),(-1,-1),.5,colors.white)]));story.append(t);story.append(Spacer(1,10))
title('5. Fundamento técnico de las decisiones difusas')
p('El diseño Mamdani permite transformar las mediciones locales en órdenes de movimiento sin disponer de una cartografía previa. Como ampliación de la descripción del sistema, se sintetizan los criterios de navegación desarrollados en el informe técnico complementario del Grupo 5. La base mantiene 45 reglas y combina el ángulo a la meta, la proximidad frontal y la diferencia de espacio lateral.')
h('5.1. Organización de la base de conocimiento')
table([['Entorno libre','Cuando la distancia frontal pertenece a Lejos, se favorece la orientación hacia la meta. Una meta al frente se asocia con avance rápido y giro recto; una desviación lateral requiere giro suave y una desviación grande exige reducir el avance y girar con mayor intensidad.'],['Proximidad frontal','Cuando se activa Muy cerca, se prioriza la evasión: se favorece el avance mínimo y el giro hacia el lado con más espacio. En v2 se fija la preferencia izquierda ante lados similares y proximidad elevada, conforme al rediseño descrito en el documento base.'],['Zona intermedia','Con distancia frontal Cerca, se reduce la velocidad y se emplea la información lateral para orientar la maniobra. La transición entre conjuntos permite combinar la búsqueda de la meta con la separación respecto a los obstáculos.']])
p('Estos criterios resumen el comportamiento de la base de reglas; no sustituyen las 45 combinaciones de los archivos FIS. Debido al solapamiento de las funciones de pertenencia y a la desdifusificación por centroide, la salida final resulta de la agregación de las reglas activas y no necesariamente coincide con el extremo del rango de velocidad o giro.')
h('5.2. Parámetros lingüísticos y trazabilidad')
p('El Anexo A.5 incorpora el cuadro numérico de las veinte funciones de pertenencia: cinco para el ángulo a la meta, tres para la distancia frontal, tres para la diferencia lateral, cinco para el giro y cuatro para la velocidad. Los conjuntos triangulares se definen mediante tres parámetros y los trapezoidales mediante cuatro. Los extremos repetidos representan los hombros de los conjuntos en los límites del dominio.')
p('La definición numérica permite revisar la réplica MATLAB/Python y preparar la futura implementación del controlador. Los dominios de salida se mantienen entre -1,5 y 1,5 rad/s para el giro y entre 0 y 0,15 m/s para el avance, según el Avance 2.')
story.append(PageBreak())
title('6. Interpretación de la evaluación y continuidad')
h('6.1. Mínimos locales y alcance del rediseño')
p('Una configuración en U puede exigir que el robot se aleje temporalmente de la meta para encontrar una salida. La información sensorial local no describe por sí sola esa estructura global. La alternancia entre orientar el robot hacia la meta y evitar el obstáculo puede producir oscilación o bloqueo. El seguimiento de borde busca mantener una decisión de rodeo durante un intervalo, sin garantizar la salida de toda geometría.')
p('En el sistema evaluado, el supervisor conserva hasta ocho segundos de las mismas tres entradas y del giro. Ante oscilación o bloqueo persistente desde seis segundos, fija el lado de rodeo y sigue el borde hasta detectar la salida o alcanzar veinte segundos. La memoria se reinicia en cada episodio. Esta descripción corresponde a la implementación del Avance 2 y evita atribuir al sistema otros umbrales no documentados en ese informe.')
h('6.2. Lectura de las evidencias incorporadas')
p('Las capturas A.1 a A.4 muestran el robot, la meta y distintas disposiciones del escenario en Gazebo. Constituyen evidencia visual del entorno; una imagen aislada no permite establecer una tasa de éxito ni confirmar por sí sola una colisión. El Anexo A.6 presenta las trayectorias comparativas de los cuatro casos específicos y permite relacionar su geometría con los resultados registrados.')
table([['Sin obstáculos','Ambas versiones alcanzan la meta.'],['Obstáculo frontal','Ambas versiones terminan por tiempo agotado.'],['Pasillo','La versión inicial alcanza la meta y v2 registra colisión.'],['Obstáculos en U','Ambas versiones registran colisión.']])
p('La evidencia respalda la conservación de v1 como referencia: en los 24 casos por versión se obtuvieron 15 metas para v1 y 14 para v2. En los veinte aleatorios se registraron 13 metas en cada versión. Por ello, el seguimiento de borde se mantiene como propuesta experimental y no se concluye una mejora global de desempeño.')
h('6.3. Continuidad del proyecto')
p('Como continuación se plantea comparar A*, el controlador difuso y DQN bajo escenarios y criterios comunes, y preparar la transferencia del controlador a una plataforma embebida. Esta etapa requiere conservar las unidades, los rangos de entrada y salida y las condiciones de seguridad. El entrenamiento neuronal documentado en este Avance 2 comprende 1500 episodios; su validación en Gazebo y el ensayo sobre el robot real continúan pendientes.')
story.append(Paragraph('Fuente del complemento: informe técnico del Grupo 5 contenido en ilovepdf_merged (2).pdf, apartados de diseño, estrategia de reglas y continuidad. Los resultados de evaluación y la descripción del supervisor se conservan del Avance2_Kairo.pdf. No se incorporan anexos del documento complementario.',s['C']))
files=[Path('C:/Users/Usuario/Pictures/Screenshots')/f'Screenshot 2026-11-09 {x}.png' for x in ['155050','155730','160729','161059','211643']]+[Path('C:/Users/Usuario/Desktop/Kairo/WhatsApp Image 2026-11-09 at 20.42.43.jpeg')]
titles=['Escenario sin obstáculos interiores visibles','Escenario con obstáculo frontal','Arena con seis obstáculos cilíndricos','Detalle del robot y la meta entre obstáculos','Variables lingüísticas y funciones de pertenencia','Trayectorias comparativas de v1 y v2']
captions=['Se observa el robot dentro de la arena y el marcador verde de la meta. La captura documenta la disposición del escenario.','Se observa un cilindro entre la zona del robot y la meta; los demás cilindros aparecen fuera de la arena en esta configuración.','La captura muestra el robot, la meta y los cilindros; el árbol de entidades identifica el mundo arena_2x2 y los seis obstáculos.','Vista cercana del robot, el marcador verde de la meta y los obstáculos cilíndricos. La selección visual del modelo no constituye una medición de contacto.','Cuadro de parámetros aportado por el equipo. Se presentan los conjuntos, el tipo de función y los parámetros de las tres entradas y dos salidas del controlador.','Las trayectorias muestran meta/meta sin obstáculos; tiempo agotado/tiempo agotado con obstáculo frontal; meta/colisión en pasillo; y colisión/colisión en U, para v1/v2 respectivamente.']
for i,(f,t,c) in enumerate(zip(files,titles,captions),1):
 story.append(PageBreak());title(f'Anexo A.{i}. {t}');im=PIL.open(f);iw,ih=im.size;scale=min(495/iw,600/ih);story.append(Image(str(f),iw*scale,ih*scale));story.append(Paragraph(f'Figura A.{i}. {c} Fuente: imagen suministrada por el equipo.',s['C']))
def footer(c,d):
 c.setStrokeColor(colors.HexColor('#b6c9dd'));c.line(50,37,545,37);c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#62778c'));c.drawString(50,25,'Proyecto Kairo | Avance 2 | Desarrollo complementario y anexos');c.drawRightString(545,25,str(d.page+2))
SimpleDocTemplate(str(tmp/'avance2_adiciones.pdf'),pagesize=(595.28,841.89),leftMargin=50,rightMargin=50,topMargin=42,bottomMargin=55).build(story,onFirstPage=footer,onLaterPages=footer)
base=PdfReader('C:/Users/Usuario/Desktop/Kairo/EVIDENCIAS/Avance2_Kairo.pdf');w=PdfWriter();w.append(base);w.append(str(tmp/'avance2_adiciones.pdf'));w.add_metadata({'/Title':'Avance 2 - Kairo - Informe integrado','/Author':'Grupo 5'});w.write(out)
r=PdfReader(out);assert len(r.pages)==10
for i in range(2):assert base.pages[i].get_contents().get_data()==r.pages[i].get_contents().get_data()
print(out);print('10 páginas; 2 originales sin modificaciones, 2 de complemento técnico y 6 anexos nuevos.')
