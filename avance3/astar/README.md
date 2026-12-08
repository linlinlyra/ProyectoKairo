# A* y Pure Pursuit

[Servicio MATLAB](../../matlab/servicio_astar.m) · [Agente ROS](../../ros2_ws/src/kairo_control/kairo_control/agente_astar.py)

El servicio genera mapas de ocupación de 5 cm, planifica con `plannerAStarGrid` y publica rutas y tiempos. El agente consulta `controllerPurePursuit` mediante JSON para cada pose. Los mapas actuales usan los cilindros del episodio y los mapas desactualizados usan los del anterior.

La preparación de un nuevo directorio de intercambio, desde la raíz en WSL con ROS cargado, se hace así:

```bash
PYTHONPATH=ros2_ws/src/kairo_control python3 scripts/preparar_astar.py resultados/avance3/astar . mundo_idealizado perfecto,desactualizado 4090 20
```

En Windows, ejecuta MATLAB con la ruta equivalente al directorio de intercambio:

```powershell
matlab -batch "addpath('C:/ProyectoKairo/matlab'); servicio_astar('C:/ProyectoKairo/resultados/avance3/astar')" -wait
```

Cuando aparezca `listo.json`, los modos se ejecutan en secuencia con `bash avance3/evaluar_wsl.sh astar_perfecto` y `bash avance3/evaluar_wsl.sh astar_desactualizado`. Al terminar ambos lotes, el archivo vacío `resultados/avance3/astar/detener` solicita el cierre del servicio.
