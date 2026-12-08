"""Prepara una copia autocontenida; no modifica el repositorio de trabajo."""
import ast,hashlib,json,shutil
from pathlib import Path
import sys
from pypdf import PdfReader


def main():
    project=Path(sys.argv[1]).resolve();delivery=project/'avance2/entrega';repo=delivery/'repositorio_avance2'
    data=json.loads((project/'avance2/resultados/resumen.json').read_text())
    if not data['todas_correctas'] or len(PdfReader(delivery/'Avance2_Kairo.pdf').pages)!=2:
        raise ValueError('No empaquetar una entrega sin auditar o sin reporte de dos páginas')
    if repo.exists() and not (repo/'.generado_avance2').exists():raise FileExistsError('La carpeta destino no es una salida propia')
    repo.mkdir(exist_ok=True);(repo/'.generado_avance2').write_text('Copia generada del Avance 2\n')
    def tree(src,dst,ignore=None):shutil.copytree(src,dst,dirs_exist_ok=True,ignore=ignore)
    tree(project/'ros2_ws/src/kairo_control',repo/'ros2_ws/src/kairo_control',shutil.ignore_patterns('__pycache__','*.pyc'))
    tree(project/'entorno_gym',repo/'entorno_gym',shutil.ignore_patterns('__pycache__','*.pyc','*.egg-info'))
    tree(project/'matlab',repo/'matlab')
    tree(project/'avance2',repo/'avance2',shutil.ignore_patterns('entrega','__pycache__','*.pyc','*.lock','*.pid','demos'))
    tree(project/'modelos/kairo_burger_wsl',repo/'modelos/kairo_burger_wsl')
    (repo/'modelos/dqn').mkdir(parents=True,exist_ok=True)
    shutil.copyfile(project/'modelos/dqn/politica.npz',repo/'modelos/dqn/politica.npz')
    common=Path('modelos/turtlebot3_simulations/turtlebot3_gazebo/models/turtlebot3_common')
    for name in ('meshes/bases/burger_base.stl','meshes/sensors/lds.stl','meshes/wheels/left_tire.stl','meshes/wheels/right_tire.stl','model.config'):
        if (project/common/name).exists():
            target=repo/common/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(project/common/name,target)
    (repo/'mundos').mkdir(exist_ok=True)
    shutil.copyfile(project/'mundos/arena_2x2_wsl.sdf',repo/'mundos/arena_2x2_wsl.sdf')
    shutil.copyfile(project/'modelos/turtlebot3_simulations/LICENSE',repo/'LICENCIA_TURTLEBOT3.txt')
    scripts=['disenar_difuso.py','redisenar_difuso.py','preparar_avance2_casos.py','evaluar_difuso_avance2.py',
        'evaluar_difuso_wsl.sh','verificar_paridad_difusa.py','verificar_difuso_wsl.sh','preparar_difuso_wsl.sh',
        'cerrar_evaluacion_avance2_wsl.sh','analizar_avance2.py','crear_demostracion_avance2.py',
        'reporte_avance2.py','ejecutar_demo_difuso.py','demostrar_difuso_wsl.sh','prueba_ros_fuente_wsl.sh','kairo_bridge.yaml',
        'verificar_cobertura_avance2_wsl.sh','validar_diagnostico_inicio.py','diagnosticar_inicio_difuso.py','diagnosticar_inicio_difuso_wsl.sh',
        'verificar_demostracion_avance2.py']
    (repo/'scripts').mkdir(exist_ok=True)
    for name in scripts:shutil.copyfile(project/'scripts'/name,repo/'scripts'/name)
    (repo/'reporte').mkdir(exist_ok=True)
    shutil.copyfile(delivery/'Avance2_Kairo.pdf',repo/'reporte/Avance2_Kairo.pdf')
    shutil.copyfile(delivery/'demostracion.html',repo/'demostracion.html')
    guide=repo/'avance2/README.md'
    guide.write_text(guide.read_text(encoding='utf-8').replace('entrega/Avance2_Kairo.pdf','../reporte/Avance2_Kairo.pdf')
        .replace('entrega/demostracion.html','../demostracion.html'),encoding='utf-8')
    (repo/'.gitignore').write_text('__pycache__/\n*.pyc\nbuild/\ninstall/\nlog/\n.venv/\n')
    (repo/'.gitattributes').write_text('* -text\n')
    (repo/'README.md').write_text('''# Proyecto Kairo — Avance 2

Entrega reproducible del controlador difuso de navegación reactiva.

- [Reporte técnico de dos páginas](reporte/Avance2_Kairo.pdf).
- [Demostración offline](demostracion.html), con datos reales registrados en Gazebo.
- [Guía completa y requisitos](avance2/README.md).
- [Tabla antes/después](avance2/resultados/tabla_antes_despues.csv).
- [Auditoría de 48 ejecuciones](avance2/resultados/resumen.json).
- [Evidencia DQN de 300 episodios](avance2/neuronal/curvas_0300.png).

Se requiere Ubuntu WSL2, ROS 2 Lyrical, Gazebo Jetty y MATLAB con Fuzzy Logic
Toolbox para regenerar el diseño. MATLAB no se necesita para ejecutar el nodo.
La ejecución usa el entorno virtual ~/kairo_gym_venv y el workspace ~/kairo_ws;
la guía explica las condiciones y comandos. Ajustar la ruta de proyecto si se
extrae en otra carpeta. Los archivos JSON/CSV conservan la procedencia original;
los analizadores resuelven las evidencias dentro de la copia extraída.

La evaluación usa localización idealizada con ruido, no encoders de un robot
físico. Las capturas preliminares están identificadas y excluidas de la tabla
oficial. Los casos conocidos de desarrollo no son una prueba independiente
del DQN ni la comparación final de cinco métodos.

Mallas TurtleBot3 de ROBOTIS: se incluye su licencia original en
LICENCIA_TURTLEBOT3.txt. El resto corresponde al trabajo del proyecto.
No se incluyeron cachés, paquetes instalados ni credenciales.
''',encoding='utf-8')
    for file in repo.rglob('*.py'):ast.parse(file.read_text(encoding='utf-8-sig'),filename=str(file))
    manifest={str(p.relative_to(repo)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in repo.rglob('*') if p.is_file() and '.git' not in p.parts and '__pycache__' not in p.parts
        and p.suffix!='.pyc' and p.name!='MANIFEST_SHA256.json'}
    (repo/'MANIFEST_SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(repo)


if __name__=='__main__':main()
