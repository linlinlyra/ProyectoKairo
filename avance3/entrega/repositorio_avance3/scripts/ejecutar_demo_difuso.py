import copy,json,sys
from pathlib import Path
import rclpy
from kairo_control.gestor_episodios import GestorEpisodios


def main():
    project,root=map(Path,sys.argv[1:3]);name=sys.argv[3]
    cases=json.loads((project/'avance2/evaluacion/casos.json').read_text())['casos']
    case=next(c for c in cases if c['nombre']==name)
    rclpy.init();node=GestorEpisodios()
    try:
        scene=node.aplicar(copy.deepcopy(case['escenario']),root/'simulacion')
        result=root/'simulacion/evaluaciones/difuso_demo'/scene['ejecucion_id']/'resultado.json'
        node.esperar(result.exists,timeout=300,detalle='fin de la demostración')
        print(result.read_text(),flush=True)
    finally:
        node.destroy_node();rclpy.shutdown()


if __name__=='__main__':main()
