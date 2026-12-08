# Avance 3 de Kairo

| Método | Código y ejecución | Resultados |
| --- | --- | --- |
| A* con mapa perfecto o anterior | [A*](astar/README.md) | [A* perfecto](../resultados/avance3/astar_perfecto) y [A* desactualizado](../resultados/avance3/astar_desactualizado) |
| Mamdani continuo o discreto | [Difuso](difuso/README.md) | [Continuo](../resultados/avance3/difuso_continuo) y [discreto](../resultados/avance3/difuso_discreto) |
| DQN sin exploración | [DQN](dqn/README.md) | [Evaluación y curvas](../resultados/avance3/dqn) |

## Instalación y ejecución

La máquina del proyecto usa Ubuntu en WSL, ROS 2 Lyrical, Gazebo Jetty y MATLAB R2023a con Navigation Toolbox y Robotics System Toolbox. ROS 2 incluye `ros_gz_bridge` y `rqt_graph`. Para una instalación en otra instancia de WSL con esa base, ejecuta desde la raíz:

```bash
project="$PWD"
source /opt/ros/lyrical/setup.bash
mkdir -p ~/kairo_ws
(cd ~/kairo_ws && colcon build --base-paths "$project/ros2_ws/src" --packages-select kairo_control)
python3 -m venv --system-site-packages ~/kairo_gym_venv
~/kairo_gym_venv/bin/python -m pip install -r entorno_gym/requirements-tested.txt
~/kairo_gym_venv/bin/python -m pip install 'scikit-fuzzy<1' scipy networkx 'torch>=2.7,<3' 'matplotlib>=3.7' 'filelock>=3.13'
```

El workspace instalado se busca en `~/kairo_ws` o en `KAIRO_ROS_WS`. El intérprete de difuso y Gymnasium está en `~/kairo_gym_venv/bin/python`.

Desde la raíz en WSL, ejecuta cada variante con `bash avance3/evaluar_wsl.sh <método>`. Los métodos son `astar_perfecto`, `astar_desactualizado`, `difuso_continuo`, `difuso_discreto` y `dqn`. Para A* inicia antes el [servicio MATLAB](astar/README.md). Los dos modos A* comparten ese servicio y se ejecutan en secuencia. El script opcional `bash avance3/evaluar_restantes_wsl.sh` ejecuta los dos modos A* y los dos difusos en ese orden.

Cada lote conserva los episodios válidos en `progreso.json`. Volver a ejecutar el mismo comando retoma el primer episodio pendiente si el protocolo coincide. El segundo argumento permite indicar otro directorio. Para ver Gazebo, usa `KAIRO_HEADLESS=false` y un directorio de evidencia nuevo. En otra terminal, después de cargar ROS, usa `ROS_DOMAIN_ID=114 rqt_graph` para visualizar el grafo DQN. Los dominios de los cinco métodos son 110–114 en el orden anterior.

El monitor decide el resultado con el reloj simulado. El evaluador concede hasta 900 segundos de reloj de pared para recibir el resultado cuando WSL ejecuta Gazebo por debajo del tiempo real.

## Demostración pareada

En PowerShell puedes grabar **un método a la vez** con estos comandos. La terminal indica cuándo pulsar Enter para iniciar y vuelve a pedir Enter para repetir el recorrido en la misma ventana.

```powershell
cd C:\ProyectoKairo
.\avance3\grabar.ps1 -Metodo dqn -Episodio 3
.\avance3\grabar.ps1 -Metodo difuso_continuo -Episodio 3
.\avance3\grabar.ps1 -Metodo astar_perfecto -Episodio 3
```

Entre tomas, cierra el método anterior con Ctrl+C en su terminal. El comando de A* prepara su propio intercambio e inicia MATLAB.

En terminales separadas de WSL, ejecuta `bash avance3/demostrar_wsl.sh astar_perfecto 3`, `bash avance3/demostrar_wsl.sh difuso_continuo 3` y `bash avance3/demostrar_wsl.sh dqn 3`. Se abrirá un Gazebo por método con el mismo episodio, en dominios 120, 121 y 122 respectivamente. El comando mantiene la ventana abierta hasta pulsar Ctrl+C. Para DQN en la demostración, abre `ROS_DOMAIN_ID=122 rqt_graph` con ROS cargado.

Para grabar desde el inicio, antepón `KAIRO_ESPERAR_ENTER=true` a cada comando. Gazebo abre y espera en la terminal. Acomoda las ventanas, inicia la grabación y pulsa Enter en cada terminal para colocar los obstáculos y arrancar cada robot. El mensaje `FIN: meta` indica llegada. Para repetir la toma, cierra el comando con Ctrl+C y ejecútalo otra vez.

La demostración requiere WSLg. Para A*, prepara un intercambio separado con la misma semilla 4090 y las 20 rutas por modo. Inicia MATLAB sobre ese intercambio y pasa su ruta WSL en `KAIRO_ASTAR_INTERCAMBIO` al comando de A*.

La prueba sin interfaz gráfica del episodio 3 desde la copia de entrega llegó a la meta con DQN. En la instalación local, `ros_gz_bridge` registró un fallo al cerrarse después de guardar el resultado. Los archivos del episodio quedaron completos.

## Protocolo y métricas

- Semilla reservada 4090, episodios 1 a 20 en los cinco casos. El episodio 0 alimenta solo el primer mapa anterior de A*. La evaluación Gymnasium usa los mismos escenarios y pesos DQN. Ambos simuladores aplican las mismas desviaciones de ruido con generadores independientes.
- Control a 5 Hz, 300 pasos como máximo, meta a 0,15 m y colisión a 0,13 m según LiDAR completo con filtro de retornos aislados. La arena y los reinicios son comunes. Se usa pose de mundo con ruido como observación de los controladores y pose de mundo como referencia del monitor.
- El cómputo se registra por decisión. Para A* se mide también la planificación en MATLAB y el cómputo de Pure Pursuit por ciclo. El resumidor acepta `--horas ASTAR DIFUSO DQN` para registrar las estimaciones del equipo y reutilizarlas en actualizaciones.
- `python3 avance3/resumir.py resultados/avance3` actualiza la [tabla comparativa](../resultados/avance3/comparacion.csv), la evidencia por episodio y la brecha DQN Gymnasium menos Gazebo en puntos porcentuales. El [resumen](../resultados/avance3/resumen.json) indica los tamaños de muestra y si el DQN alcanzó el 70 % cuando dispone de 20 episodios válidos.
