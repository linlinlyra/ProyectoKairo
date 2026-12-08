from pathlib import Path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from pypdf import PdfReader,PdfWriter
from PIL import Image as PIL
root=Path('C:/ProyectoKairo'); temp=root/'tmp/pdfs'; out=root/'output/pdf/Avance1_grupo5_informe_actualizado.pdf'
paths=[Path('C:/Users/Usuario/AppData/Local/Temp/codex-clipboard-8afd6436-d516-4866-953d-e67e0e570ce1.png'),Path('C:/Users/Usuario/Pictures/Screenshots/Captura de pantalla 2026-11-03 170723.png'),Path('C:/Users/Usuario/AppData/Local/Temp/codex-clipboard-1980bdfe-6ad8-43a6-ab37-23c514c5d2c7.png'),Path('C:/Users/Usuario/AppData/Local/Temp/codex-clipboard-2cc0ed42-228f-481b-9b5f-2d9914a63648.png'),Path('C:/Users/Usuario/AppData/Local/Temp/codex-clipboard-504a5cb4-9d8b-4a59-8a29-839a0c3699fa.png')]
styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='BodyR',fontName='Helvetica',fontSize=10,leading=13,spaceAfter=9,textColor=colors.HexColor('#25354b'))); styles.add(ParagraphStyle(name='CapR',parent=styles['BodyR'],fontSize=9,leading=12,alignment=TA_CENTER,textColor=colors.HexColor('#52667a')))
styles['Heading1'].textColor=colors.HexColor('#1b354f'); styles['Heading1'].fontSize=17; styles['Heading1'].leading=21
styles['Heading2'].textColor=colors.HexColor('#2169a5'); styles['Heading2'].fontSize=13
story=[]
def p(t):story.append(Paragraph(t,styles['BodyR']))
def h(t):story.append(Paragraph(t,styles['Heading2']))
def pic(path,w=470,maxh=330):
 im=PIL.open(path); iw,ih=im.size; s=min(w/iw,maxh/ih); story.append(Image(str(path),iw*s,ih*s));story.append(Spacer(1,7))
def cap(t):story.append(Paragraph(t,styles['CapR']))
def table(rows,widths):
 data=[[Paragraph(str(x),ParagraphStyle(name='cell',fontName='Helvetica-Bold' if j==0 else 'Helvetica',fontSize=8.4,leading=11,textColor=colors.white if j==0 else colors.HexColor('#25354b'))) for x in r] for j,r in enumerate(rows)]
 t=Table(data,colWidths=widths,repeatRows=1,hAlign='CENTER');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#193c50')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#edf4f7')]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#b7cbd4'))]));story.append(t);story.append(Spacer(1,10))
story.append(Paragraph('1. Integración de ROS 2 y Gazebo en Ubuntu WSL2',styles['Heading1']))
p('El equipo integró el entorno de simulación física con los mundos, las mallas y los scripts disponibles. Según la evidencia técnica aportada, se añadió una variante operativa para Gazebo Jetty en Ubuntu WSL2 y un paquete ament_python denominado kairo_control, compilado con Colcon. El entorno documentado corresponde a Ubuntu 26.04, ROS 2 Lyrical y Gazebo Sim 10.5. MATLAB R2023a se ejecuta en Windows y se comunica con el nodo ROS mediante archivos JSON identificados por solicitud y UUID.')
p('La integración permite obtener las mediciones del entorno, construir el estado del robot, solicitar las acciones de control y registrar el desarrollo de cada episodio. Esta configuración complementa la descripción inicial del proyecto y documenta la plataforma empleada en las pruebas físicas de simulación.')
h('1.1. Arena de simulación de 2 × 2 m')
p('El escenario consiste en una arena de 2 × 2 m delimitada por paredes, con seis obstáculos cilíndricos reubicables. La distribución permite evaluar la navegación entre obstáculos y comparar las decisiones de los controladores bajo condiciones reproducibles. La Figura 1.1 presenta la arena implementada en Gazebo.')
pic(paths[1],470,300);cap('Figura 1.1. Arena de 2 × 2 m con seis obstáculos cilíndricos en Gazebo. Fuente: captura aportada por el equipo.')
story.append(PageBreak())
h('1.2. Flujo de ejecución y adquisición sensorial')
p('Gazebo intercambia los tópicos /scan y /odom mediante ros_gz_bridge. El emulador transforma el barrido en cinco mediciones de rango; el nodo de estado reúne estas lecturas y la información relativa a la meta en un vector de siete valores. MATLAB calcula la ruta y el seguimiento, mientras agente_astar valida y publica los comandos de movimiento en /cmd_vel.')
table([['Nodo / interfaz','Función documentada'],['ros_gz_bridge','Puente de /scan, /odom, /cmd_vel y /clock, además de los servicios de control y movimiento de entidades.'],['emulador_sensores','Cinco sectores de 15° centrados en +70°, +35°, 0°, -35° y -70°. Se obtiene el mínimo por sector, con alcance de 2 m y ruido gaussiano configurable de sigma = 0,01 m.'],['estado','Publicación de /estado_kairo (Float64MultiArray, siete valores) una vez por barrido nuevo; incluye marcas de tiempo, validación y vigilancia de actualización.'],['gestor_episodios','Pausa el controlador, detiene el accionamiento, mueve los seis cilindros, el robot y la meta; reinicia los datos y registra el escenario aplicado.'],['agente_astar','Solicita el control de MATLAB con UID, valida las velocidades y su antigüedad, y publica geometry_msgs/Twist.'],['monitor_episodios','Registra metas, colisiones, tiempo y trayectoria a partir de la pose real, independientemente del criterio de seguimiento.']],[105,365])
h('1.3. Espacio de acciones discretas')
p('La tabla siguiente incorpora la configuración de acciones mostrada en la evidencia suministrada. Cada índice define una velocidad lineal y una velocidad angular. Los giros fuertes reducen la velocidad de avance a 0,05 m/s. Para esta configuración se emplean magnitudes angulares de 0,5 y 1,2 rad/s, que actualizan los valores de 0,75 y 1,5 rad/s descritos en la formulación inicial del MDP.')
table([['Índice','Acción','v (m/s)','omega (rad/s)'],['0','Recto','0,15','0'],['1','Izquierda suave','0,15','+0,5'],['2','Izquierda fuerte','0,05','+1,2'],['3','Derecha suave','0,15','-0,5'],['4','Derecha fuerte','0,05','-1,2']],[50,190,110,120])
cap('Tabla 1.3. Acciones discretas de control. Fuente: tabla aportada por el equipo.')
story.append(PageBreak())
h('1.4. A* oficial y seguimiento físico en Gazebo')
p('La implementación evaluada en Gazebo utiliza los componentes de MATLAB binaryOccupancyMap(2,2,20), plannerAStarGrid y controllerPurePursuit. La rejilla presenta celdas de 5 cm y se aplica un inflado conservador que considera el radio del cilindro de 0,075 m, un radio de seguridad de 0,13 m y un margen de 0,025 m. El seguidor continuo utiliza una velocidad deseada de 0,12 m/s, un límite angular de 1,2 rad/s y una distancia de anticipación de 0,18 m.')
p('La planificación busca en cuatro direcciones. En el modo de mapa perfecto se utilizan las posiciones de los cilindros del episodio k; en el modo desactualizado se emplean únicamente las posiciones del episodio k-1. El episodio 0 se genera mediante la misma secuencia y se utiliza como mapa previo. No se incorporan ocupaciones para forzar una ruta. Ambos modos comparten las posiciones reales, el ruido, el modelo y el control, con semilla 4310.')
table([['Modo / n','Metas','Colisiones','Tiempo agotado','Sin ruta','Longitud real media (m)'],['Perfecto / 10','3','7','0','0','0,986'],['k-1 / 10','1','6','3','3','0,744']],[100,49,65,78,58,120])
cap('Tabla 1.4. Resultados de A* y Pure Pursuit en Gazebo: diez episodios por modo.')
# Se conserva la gráfica original suministrada, sin alterar sus valores.
im=PIL.open(paths[4]); im.crop((15,274,695,510)).save(temp/'grafica_astar.png')
pic(temp/'grafica_astar.png',470,210);cap('Figura 1.4. Distribución de metas, colisiones y tiempo agotado en los dos modos evaluados.')
p('En el mapa perfecto se registraron tres metas y siete colisiones, equivalentes a un 30 % de éxito. En el mapa desactualizado se obtuvo una meta, seis colisiones y tres episodios con tiempo agotado, equivalentes a un 10 % de éxito. La condición «sin ruta» se reporta por separado: la evidencia no permite tratarla como una categoría terminal adicional a las representadas en la gráfica.')
p('Estos resultados corresponden al seguimiento físico simulado en Gazebo y se presentan separados de los veinte episodios cinemáticos de MATLAB descritos en el informe base. Por tanto, las tasas de éxito del 100 % y 90 % del ensayo inicial no describen el desempeño de esta evaluación física. La diferencia evidencia la necesidad de revisar la ejecución y el seguimiento antes de extrapolar la eficacia de la planificación al entorno físico simulado.')
def footer(c,d):
 c.setStrokeColor(colors.HexColor('#b6c9dd'));c.line(42,35,553,35);c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#62778c'));c.drawString(42,23,'Proyecto 5 | Complemento técnico del Avance 1');c.drawRightString(553,23,f'Complemento {d.page}')
SimpleDocTemplate(str(temp/'complemento.pdf'),pagesize=(595.28,841.89),leftMargin=50,rightMargin=50,topMargin=40,bottomMargin=65).build(story,onFirstPage=footer,onLaterPages=footer)
story=[]
for i,(path,title) in enumerate(zip(paths,['Esquema de los cinco sensores de rango','Arena implementada en Gazebo','Evidencia de la integración ROS 2 y Gazebo','Tabla de acciones discretas','Evaluación de A* oficial en Gazebo']),1):
 story.append(Paragraph(f'Anexo complementario {i}. {title}',styles['Heading1']));pic(path,480,640);cap(f'Evidencia original aportada por el equipo: {title.lower()}.')
 if i<len(paths):story.append(PageBreak())
SimpleDocTemplate(str(temp/'anexos.pdf'),pagesize=(595.28,841.89),leftMargin=45,rightMargin=45,topMargin=45,bottomMargin=40).build(story)
base=PdfReader('C:/Users/Usuario/Desktop/Kairo/EVIDENCIAS/Avance1 grupo5.pdf');writer=PdfWriter();writer.add_page(base.pages[0]);writer.append(str(temp/'complemento.pdf'))
for page in base.pages[1:]:writer.add_page(page)
writer.append(str(temp/'anexos.pdf'));writer.add_metadata({'/Title':'Avance 1 - Grupo 5 - Informe actualizado','/Author':'Grupo 5'});writer.write(out)
check=PdfReader(out);assert check.pages[0].get_contents().get_data()==base.pages[0].get_contents().get_data();print(out);print('Paginas:',len(check.pages));print('Complemento:',len(PdfReader(temp/'complemento.pdf').pages));print('Portada: contenido original verificado')


