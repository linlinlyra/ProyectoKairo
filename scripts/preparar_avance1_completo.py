"""Crea una copia de trabajo; conserva todos los aportes recibidos y el PDF original."""
from pathlib import Path
import hashlib,json,shutil,zipfile

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path('C:/Users/Usuario/Desktop/Kairo/ProyectoKairo_AVANCE1')
TARGET=ROOT/'ProyectoKairo_AVANCE1'


def main():
    if TARGET.exists():raise FileExistsError('La copia ya existe; no sobrescribirla automáticamente')
    shutil.copytree(SOURCE,TARGET)
    originals=TARGET/'aportes_originales';originals.mkdir()
    for name in ('Avance1 grupo5.pdf','robot_companero.m','matlab_original.txt','dqn_run1.zip','entorno_gym.zip'):
        shutil.copyfile(SOURCE/name,originals/name)
    # Respaldar scripts Windows antes de agregar wrappers y módulos ROS.
    shutil.copytree(TARGET/'scripts',originals/'scripts_windows')
    def tree(src,dst):shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.egg-info'))
    tree(ROOT/'ros2_ws/src/kairo_control',TARGET/'ros2_ws/src/kairo_control')
    tree(ROOT/'modelos/kairo_burger_wsl',TARGET/'modelos/kairo_burger_wsl')
    # Mantener los SDF Windows; añadir el mundo WSL si no es idéntico al recibido.
    world=TARGET/'mundos/arena_2x2_wsl.sdf'
    if world.exists():shutil.copyfile(world,originals/'arena_2x2_wsl_recibida.sdf')
    shutil.copyfile(ROOT/'mundos/arena_2x2_wsl.sdf',world)
    tree(ROOT/'entorno_gym',TARGET/'entorno_gym')
    with zipfile.ZipFile(SOURCE/'entorno_gym.zip') as z:
        for item in z.infolist():
            if item.is_dir():continue
            rel=Path(item.filename)
            if rel.is_absolute() or '..' in rel.parts:raise ValueError('Ruta no segura en ZIP')
            dest=originals/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(item))
    for name in ('servicio_astar.m','README_ASTAR.md'): 
        (TARGET/'matlab').mkdir(exist_ok=True);shutil.copyfile(ROOT/'matlab'/name,TARGET/'matlab'/name)
    scripts=('kairo_bridge.yaml','comparar_gazebo_gym.py','verificar_rangos_ros.py','evaluar_astar.py','informe_astar.py',
        'prueba_gym_wsl.sh','prueba_ros_fuente_wsl.sh','iniciar_kairo_wsl.sh','preparar_astar.py','piloto_astar_wsl.sh',
        'detener_piloto_astar_wsl.sh')
    for name in scripts:shutil.copyfile(ROOT/'scripts'/name,TARGET/'scripts'/name)
    manifest={p.relative_to(SOURCE).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
        for p in SOURCE.rglob('*') if p.is_file()}
    (originals/'MANIFEST_RECIBIDO.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    (TARGET/'ORIGEN_Y_ALCANCE.md').write_text('''# Avance 1 corregido - documento original

Origen: carpeta recibida el 10 de noviembre de 2026. Se conserva su contenido,
incluidos los extras. Los archivos previos están respaldados en aportes_originales.
La referencia es exclusivamente la sección 4 del documento original: arena 2x2,
cinco sectores, Gymnasium, A* y MDP. No se aplican los requisitos de la rúbrica
discordante de 4x4, cámara y estaciones.

Esta copia incorpora la base ROS 2 probada del proyecto. Sus nuevas evaluaciones
y el reporte actualizado se guardan por separado; no se reescriben resultados
de Avance 2. Los ZIP DQN y el código MATLAB recibido se conservan como aportes
históricos, no como sustitutos de la evaluación A* ROS/Gazebo requerida.
''',encoding='utf-8')
    print(TARGET)


if __name__=='__main__':main()
