# Avance 2 de Kairo

Este paquete corresponde al controlador difuso de navegación reactiva.
No debe confundirse con la comparación final de cinco métodos ni con el
trabajo posterior en un robot físico. Las salidas son preparación para
revisión y presentación; no se envían automáticamente a una plataforma.

## Entregables

| Requisito | Evidencia |
|---|---|
| Mamdani, centroide y membresías triangulares/trapezoidales | `diseno/kairo_difuso_v1.fis`, `kairo_difuso_v2.fis`, JSON y CSV de reglas |
| Diseño y revisión en MATLAB | `matlab/disenar_difuso.m`, `abrir_difuso_diseno.m`, archivos MAT/FIS |
| Réplica scikit-fuzzy y nodo ROS | `ros2_ws/src/kairo_control/kairo_control/politica_difusa.py` y `controlador_difuso.py` |
| Diez entradas MATLAB/Python, menos del 2 % del rango | `diseno/paridad_v1.csv`, `paridad_v2.csv`, `verificacion_v1.json`, `verificacion_v2.json` |
| Agente Gym y discretización normalizada | `FuzzyPolicy.act`, prueba funcional en verificación; modo ROS `discreto` |
| Cuatro escenarios y veinte aleatorios | `evaluacion/casos.json`, carpetas `v1_validado` y `v2_validado` |
| Atrapamientos y ciclo antes/después | `resultados/tabla_antes_despues.csv`, `resumen.json` e informe |
| Adelanto DQN de al menos 300 episodios | `neuronal/curvas_0300.png`, historial de 1500, primeros 300 y procedencia |
| Reporte de dos páginas | `../reporte/Avance2_Kairo.pdf` |
| Demostración y repositorio | `../demostracion.html`, ejecución en Gazebo y repositorio local empaquetado |

Las rutas de código de la tabla son relativas a la raíz del repositorio;
las de diseño, resultados y evaluación son relativas a `avance2/`.

## Condiciones declaradas

Resultado terminado: v1 alcanzó 15/24 metas y v2, 14/24. En los veinte
aleatorios, ambas lograron 13/20. El rediseño no mejoró la tasa de metas y
aumentó los casos con indicador de estancamiento de 11 a 16 sobre el total.
Se conserva v1 como referencia; v2 se entrega como ciclo de rediseño
experimental, con sus limitaciones registradas.

Los lotes oficiales contienen 24 casos cada uno, con semilla 4200. Usan
la misma geometría, física, ruido y criterio de terminación. La posición
observada es localización idealizada del mundo con ruido (0,005 m y
0,01 rad); las distancias añaden 0,01 m. Esto permite estudiar el
controlador sin la deriva de ruedas ya medida, pero no constituye una
prueba de localización de encoders ni del robot real. La opción general
de lanzamiento continúa usando ruedas salvo argumento explícito.

El criterio de colisión usa todo el LiDAR y el umbral de 0,13 m al centro.
Una validación de calidad descarta un único retorno menor de 0,25 m
cuando **ambos** vecinos válidos lo superan en más de 0,08 m. No elimina
grupos de retornos cercanos. Se diagnosticó una anomalía de 0,149 m entre
vecinos de 0,329 y 0,331 m; el diagnóstico se conserva en
`diagnostico_inicio/`. La opción permanece desactivada por defecto y se
activa de la misma forma en ambos lotes de este avance. Se probaron
obstáculos reales de varios rayos, cierre circular y vecinos inválidos.

La captura `evaluacion/v1` es preliminar y no entra en las tablas. No se
mezclan sus doce resultados con los 48 de los lotes oficiales. Colisiones
y tiempos agotados válidos no se repiten para buscar un resultado mejor.

## Diseño y rediseño

El FIS usa exactamente tres entradas: ángulo de meta, mínimo frontal y
diferencia de espacios laterales. Contiene 45 reglas y dos salidas: avance
y giro. El signo positivo de giro y de lado libre corresponde a izquierda.
Las reglas, membresías y parámetros están en los archivos JSON y FIS.

La versión 2 modifica las reglas 2 y 11 para no invertir el giro al tener
frente muy cercano y lados similares. El supervisor de borde guarda hasta
8 s de esas mismas tres entradas y del giro, detecta oscilación/bloqueo
desde 6 s y mantiene una decisión de rodeo hasta salida o 20 s. No añade
pose real ni distancia a la meta como entradas adicionales al supervisor.
El FIS exportado es la parte estática; la memoria temporal se implementa
por separado y tiene una secuencia de paridad de 91 pasos en MATLAB/Python.

El indicador externo de estancamiento usa pose real para **evaluar**, no
para decidir: ventana de 6 s sin mejorar 3 cm hacia la meta, dentro de
0,30 m de excursión local. Puede señalar rodeos lentos que después
terminan en meta. Se reportan esos casos también.

## Ejecutar y verificar

El entorno utilizado es Ubuntu WSL2 con ROS 2 Lyrical y Gazebo Jetty.
Se necesita `~/kairo_ws/install/setup.bash` y un entorno virtual
`~/kairo_gym_venv` con las dependencias de `requirements_avance2.txt`.
Los scripts detectan la raíz del repositorio. Desde Ubuntu:

Si se extrae el paquete en una instalación nueva que ya tiene ROS 2,
Gazebo, `ros-lyrical-ros-gz`, Colcon y `python3-venv`, preparar una vez
el entorno y el paquete ROS. Ejecutar desde la raíz extraída:

```bash
source /opt/ros/lyrical/setup.bash
python3 -m venv --system-site-packages ~/kairo_gym_venv
~/kairo_gym_venv/bin/python -m pip install -r avance2/requirements_avance2.txt
colcon build --base-paths ros2_ws/src --build-base "$HOME/kairo_ws/build" \
  --install-base "$HOME/kairo_ws/install" --symlink-install
source ~/kairo_ws/install/setup.bash
```

Para las verificaciones en el entorno ya preparado:

```bash
cd /mnt/c/ProyectoKairo
source /opt/ros/lyrical/setup.bash
bash scripts/verificar_difuso_wsl.sh v1
bash scripts/verificar_difuso_wsl.sh v2
```

Para regenerar el diseño en MATLAB, ajustar la ruta a la carpeta extraída:

```matlab
addpath('C:/ProyectoKairo/matlab');
disenar_difuso('C:/ProyectoKairo','v1');
disenar_difuso('C:/ProyectoKairo','v2');
verificar_supervisor_difuso('C:/ProyectoKairo');
abrir_difuso_diseno('C:/ProyectoKairo','v2');
```

El último comando abre el FIS en Fuzzy Logic Designer. No es necesario
mantener MATLAB abierto durante la ejecución del nodo Python.

Para reproducir los 48 casos **en carpetas nuevas**, conservando los datos:

```bash
ROOT="$(pwd)"
bash scripts/evaluar_difuso_wsl.sh v1 "$ROOT/avance2/reproduccion/v1_validado"
bash scripts/evaluar_difuso_wsl.sh v2 "$ROOT/avance2/reproduccion/v2_validado"
~/kairo_gym_venv/bin/python scripts/analizar_avance2.py "$ROOT" \
  "$ROOT/avance2/reproduccion" "$ROOT/avance2/resultados_reproduccion"
```

Un lote interrumpido puede reanudarse con su misma carpeta; se conservan
los casos confirmados y los fallos de infraestructura quedan aparte.
La física y entrega de mensajes conservan variabilidad entre ejecuciones.
No se promete obtener trayectorias idénticas.

Para regenerar las gráficas y tablas de los datos conservados:

```bash
~/kairo_gym_venv/bin/python scripts/analizar_avance2.py "$(pwd)"
```

La generación del PDF y su revisión como imágenes usan, además, los paquetes
de `avance2/requirements_informe.txt`. En un entorno Python con esas
dependencias, ejecutar `python scripts/reporte_avance2.py RUTA_DEL_PROYECTO`.
La demostración se regenera con
`python scripts/crear_demostracion_avance2.py RUTA_DEL_PROYECTO`.

## Demostración

Abrir `../demostracion.html` en un navegador: permite elegir los
24 casos, reproducir antes/después, cambiar velocidad y ver las órdenes
de avance/giro y el modo de control. Es una reconstrucción 2D de los
datos registrados, no una captura de la interfaz de Gazebo.

Para una demostración **en vivo en Gazebo** con WSLg:

```bash
bash scripts/demostrar_difuso_wsl.sh obstaculo_frontal
```

También admite `sin_obstaculos`, `pasillo`, `obstaculos_U` o el nombre de
un aleatorio. Cerrar con Ctrl+C. Los datos de esa demostración van a una
carpeta nueva y no se agregan a la evaluación.

## Referencias y procedencia

- [MathWorks: mamfis](https://www.mathworks.com/help/fuzzy/mamfis.html).
- [MathWorks: evalfis](https://www.mathworks.com/help/fuzzy/mamfis.evalfis.html).
- [scikit-fuzzy: API y centroide](https://scikit-fuzzy.github.io/scikit-fuzzy/api/index.html).
- Documento del proyecto: sección 5, Avance 2.
- Mallas TurtleBot3: ROBOTIS, licencia original incluida en el paquete.

La comparación antes/después utiliza casos conocidos durante desarrollo.
No es la prueba independiente final ni demuestra el objetivo DQN de
14/20 metas. No se utilizó la semilla reservada 4090. Los resultados,
incluidos los desfavorables, deben mantenerse al presentar el avance.
