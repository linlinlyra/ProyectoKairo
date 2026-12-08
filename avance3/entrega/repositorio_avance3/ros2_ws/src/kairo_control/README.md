# Sensores y estado ROS 2 de Kairo

Lee `/scan` y publica `/rango_0` a `/rango_4` como
`sensor_msgs/msg/Range`, cada 0,2 segundos de tiempo simulado.
Los sectores son de 15 grados, centrados en +70, +35, 0, -35 y -70
grados, respectivamente. Cada lectura es el mínimo del sector,
recortado a 2 metros, con ruido gaussiano opcional.

## Ejecución desde Ubuntu WSL2

En terminales separadas:

```bash
bash /mnt/c/ProyectoKairo/scripts/iniciar_kairo_wsl.sh sim
```

```bash
bash /mnt/c/ProyectoKairo/scripts/iniciar_kairo_wsl.sh bridge
```

```bash
bash /mnt/c/ProyectoKairo/scripts/iniciar_kairo_wsl.sh sensores
```

Para agregar ruido reproducible (sigma de 1 cm):

```bash
bash /mnt/c/ProyectoKairo/scripts/iniciar_kairo_wsl.sh sensores -p sigma:=0.01 -p seed:=42
```

Ejecuta un emulador por dominio ROS. La semilla inicializa el ruido al
arrancar el nodo y el gestor de episodios vuelve a inicializar el generador
mediante `/kairo/reiniciar_sensores` en cada reinicio.

## Verificación

Con los tres procesos activos y sin ruido:

```bash
source /opt/ros/lyrical/setup.bash
export PYTHONPATH=/mnt/c/ProyectoKairo/ros2_ws/src/kairo_control:$PYTHONPATH
python3 /mnt/c/ProyectoKairo/scripts/verificar_rangos_ros.py
```

La prueba compara los rangos con el escaneo que los originó, comprueba
metadatos y frecuencia y también verifica sectores, lecturas inválidas y
cobertura incompleta mediante un escaneo sintético.

Para una prueba completa aislada, sin iniciar procesos manualmente:

```bash
bash /mnt/c/ProyectoKairo/scripts/prueba_sensores_wsl.sh
```

## Compilación opcional del paquete

La ejecución anterior funciona sin colcon. Para instalar el paquete ROS:

```bash
sudo apt update
sudo apt install python3-colcon-common-extensions python3-setuptools
mkdir -p ~/kairo_ws
cd ~/kairo_ws
source /opt/ros/lyrical/setup.bash
colcon build --base-paths /mnt/c/ProyectoKairo/ros2_ws/src --packages-select kairo_control
source install/setup.bash
ros2 run kairo_control emulador_sensores --ros-args -p use_sim_time:=true
```

## Convenciones y límites

Las lecturas conservan el tiempo de adquisición del LaserScan. El timer
usa el reloj ROS; con `use_sim_time:=true`, se pausa junto con Gazebo.
Escaneos de más de un segundo simulado o de un instante futuro tras un
reset dejan de generar publicaciones hasta recibir un escaneo válido.
El valor +inf del LiDAR se interpreta como ausencia de retorno; NaN y
mediciones fuera de su rango declarado se descartan. Si un sector no
tiene datos utilizables, no se publica el conjunto de cinco lecturas.

Los marcos `kairo_rango_0` a `kairo_rango_4` se publican en `/tf_static`,
con el origen en el LiDAR y el eje X girado hacia cada sector. Representan
sensores virtuales, no las posiciones definitivas de los HC-SR04 físicos.
Esto no crea el árbol TF completo del robot.

## Estado de siete valores

Con Gazebo, bridge y sensores activos, iniciar en otra terminal Ubuntu:

```bash
bash /mnt/c/ProyectoKairo/scripts/iniciar_kairo_wsl.sh estado
```

Consultar la salida:

```bash
source /opt/ros/lyrical/setup.bash
ros2 topic echo /estado_kairo --once
```

`/estado_kairo` es `std_msgs/msg/Float64MultiArray` a 5 Hz de tiempo
simulado. El orden es `[r0/2, r1/2, r2/2, r3/2, r4/2, d_meta/2.83,
angulo_meta/pi]`. Las distancias normalizadas están en [0, 1] y el ángulo
en [-1, 1], positivo hacia la izquierda. En la posición exacta de la meta,
el ángulo se define como cero. El nodo no envía comandos de movimiento.

El script de estado individual usa `config/escenario_inicial.json` del paquete fuente, que
corresponde al arranque de `arena_2x2_wsl.sdf`: robot en (-0.75, 0),
orientación cero y meta en (0, 0). No utiliza el antiguo
`resultados/escenario_actual.json`, que describe otro episodio.

Para usar el ejecutable instalado, recompilar después de estos cambios:

```bash
source /opt/ros/lyrical/setup.bash
cd ~/kairo_ws
colcon build --base-paths /mnt/c/ProyectoKairo/ros2_ws/src --packages-select kairo_control
source install/setup.bash
ros2 run kairo_control estado --ros-args -p use_sim_time:=true
```

La ejecución instalada usa la copia de la configuración en el directorio
share del paquete. Para modificar un escenario sin recompilar, pasar
explícitamente un archivo externo:

```bash
ros2 run kairo_control estado --ros-args -p use_sim_time:=true \
  -p escenario:=/mnt/c/ProyectoKairo/ros2_ws/src/kairo_control/config/escenario_inicial.json
```

El nodo recarga el JSON durante la ejecución. `meta.x` y `meta.y` son
coordenadas del mundo en metros. `odom_en_mundo` contiene la posición y
orientación del origen de odometría en el mundo, y el `frame_id` esperado
en `/odom`. Se aplica una transformación plana completa, incluida la
rotación, antes de calcular distancia y ángulo a la meta.

**Cambiar el JSON no mueve el robot, obstáculos ni marcador visual.**
Después de reubicar físicamente al robot, el futuro gestor de episodios
deberá actualizar esta transformación junto con el escenario. Si la pose
actual del robot en odom es (xo, yo, to) y la pose colocada en el mundo es
(xw, yw, tw), usar yaw = tw - to, x = xw - cos(yaw)*xo + sin(yaw)*yo,
y = yw - sin(yaw)*xo - cos(yaw)*yo. El nodo no estima esta relación
automáticamente. La odometría puede acumular deriva.

La salida se suspende ante archivo ausente o inválido, lecturas no
finitas, rangos incoherentes, marcos incorrectos o entradas de más de
`max_edad` segundos (1.0 por defecto). Los cinco sectores deben compartir
el tiempo de un mismo escaneo. Se conserva un historial de hasta 500
muestras de odometría y se elige la más cercana al instante del escaneo,
para absorber retrasos del renderizado del LiDAR; puede diferir como máximo
`max_desfase` segundos (0.3 por defecto). Tras un cambio del escenario o
retroceso del reloj, se esperan nuevas entradas. El mensaje de estado no
tiene cabecera temporal; los consumidores deben vigilar su recepción.

Prueba aislada del paquete compilado, sin modificar el escenario fuente:

```bash
bash /mnt/c/ProyectoKairo/scripts/prueba_estado_wsl.sh
```

Incluye pruebas geométricas (normalización, signos, cruce de ±pi,
transformación rotada, meta alcanzada y entradas inválidas), y una prueba
con Gazebo que verifica el estado inicial, cambio de meta, suspensión por
JSON inválido y recuperación. Sus procesos se detienen al finalizar.

## Gestor de episodios en ROS 2

Para trabajar con episodios, usar el arranque conjunto en lugar de abrir
por separado simulador, bridge, sensores, estado y monitor. Cerrar esas instancias
antes de usar el launch para evitar duplicados.

Después de compilar y cargar `~/kairo_ws/install/setup.bash`:

```bash
ros2 launch kairo_control kairo.launch.py
```

Este launch abre el mundo WSL y conecta tópicos y servicios de Gazebo.
El nodo de estado espera `resultados/wsl/escenario_actual.json`. Si aún
no existe, permanece esperando hasta que se aplique el primer episodio.

En otra terminal Ubuntu:

```bash
source /opt/ros/lyrical/setup.bash
source ~/kairo_ws/install/setup.bash
ros2 run kairo_control gestor_episodios --seed 42 --episodio 1 \
  --salida /mnt/c/ProyectoKairo/resultados/wsl
```

Para pasar al siguiente escenario, repetir el comando con `--episodio 2`.
Para volver a generar la misma geometría, usar la misma pareja de semilla
y número de episodio. El episodio 0 también se admite para el mapa previo
que necesita A* con mapa desactualizado. Cada invocación aplica un episodio
y termina; no avanza automáticamente al siguiente ni ejecuta un controlador.

El gestor reutiliza el generador del proyecto original: seis cilindros,
arena de 2 x 2 m, rejilla de 5 cm y prueba de conectividad con obstáculos
inflados. La conectividad es una comprobación geométrica aproximada.

Durante cada cambio:

1. Marca el escenario como `reiniciando`, suspendiendo el estado.
2. Envía velocidad cero y deshabilita temporalmente DiffDrive.
3. Verifica que el robot está detenido, tanto por odometría como por poses.
4. Pausa el mundo y coloca los seis cilindros, Kairo y el marcador de meta
   mediante el servicio bloqueante de Gazebo expuesto en ROS 2.
5. Reanuda para asentar la física y comprobar las ocho poses del mundo:
   error de posición máximo 1,5 cm y orientación máxima 0,03 rad.
6. Recalcula `odom_en_mundo` con una pareja de pose global y odometría
   separadas como máximo 0,1 s. No supone que la odometría sea cero.
7. Reinicia el emulador de sensores (caché y secuencia de ruido), escribe
   el escenario listo de forma atómica, habilita el robot y reanuda Gazebo.

El emulador reinicia el ruido con su parámetro `seed` (42 por defecto),
sin consumir muestras durante la pausa final. La misma geometría se
regenera exactamente; el asentamiento físico puede introducir pequeñas
diferencias de pose y lecturas entre reinicios.

La pose global se publica únicamente para verificar la colocación y
calibrar el origen de odometría. El estado de navegación continúa usando
`/odom` y los cinco rangos. Se añadió una copia del modelo Burger en
`modelos/kairo_burger_wsl/model.sdf` con PosePublisher; el modelo original
de Windows se conserva. Las poses de verificación viajan por
`/kairo/poses_mundo`, separado del árbol `/tf`.

El reloj global y la odometría acumulada continúan. El manifiesto guarda
`inicio_sim_ns` como instante de preparación, `publicar_desde_ns` para
rechazar lecturas anteriores al reinicio y la transformación actualizada.
Los criterios de parada usados para verificar el reinicio son velocidad
lineal menor a 0,005 m/s y angular menor a 0,02 rad/s.

Archivos de salida:

- `resultados/wsl/escenario_actual.json`: configuración vigente que lee estado.
- `resultados/wsl/episodio_NNN_seed_SEMILLA.json`: manifiesto de cada escenario.

Repetir la misma pareja de semilla/episodio reemplaza su manifiesto. Los
archivos antiguos de `resultados/` para Windows no se modifican. Estos
manifiestos describen la preparación del escenario. Los resultados de
navegación los guarda el monitor descrito a continuación.

Detener teleoperación y controladores antes de invocar el gestor. Si
detecta otros publicadores ROS de `/cmd_vel`, aborta el cambio. También
impide dos gestores simultáneos en el mismo directorio de resultados.
Si falla después de iniciar un cambio, deja el escenario en estado
`error`, el mundo pausado y el accionamiento bloqueado. Corregida la causa,
otra invocación del gestor puede volver a preparar el episodio. No se
publica como listo un escenario parcialmente aplicado.

Generar la geometría sin modificar Gazebo ni escribir manifiestos:

```bash
ros2 run kairo_control gestor_episodios --seed 42 --episodio 1 --dry-run
```

Para arrancar sin interfaz gráfica o usar otro directorio de resultados:

```bash
ros2 launch kairo_control kairo.launch.py headless:=true salida:=/tmp/kairo_resultados
```

En ese caso, usar el mismo directorio en `gestor_episodios --salida`.
El argumento `proyecto` del launch permite cambiar `/mnt/c/ProyectoKairo`.

Prueba aislada de episodios:

```bash
bash /mnt/c/ProyectoKairo/scripts/prueba_episodios_wsl.sh
```

Compila el paquete, ejecuta las pruebas geométricas y arranca el launch
sin interfaz en un dominio ROS y partición Gazebo separados. Coloca los
episodios 1, 2 y 1 con semilla 42, mueve el robot antes del segundo reset,
comprueba la actualización del estado y verifica la repetición del
escenario. Las pruebas usan resultados temporales.

## Monitor de finalización y métricas

El launch inicia `monitor_episodios` por defecto. Cada episodio se arma
al leer un manifiesto listo del gestor actualizado, con un `ejecucion_id`
único. El conteo de evaluación empieza con los primeros datos válidos y
sincronizados de `/scan` y `/odom`, tras el asentamiento del escenario.
Desde entonces son 300 pasos de 0,2 s, es decir, 60 segundos simulados.
Una pausa de Gazebo no consume pasos. Se conserva por separado el instante
de preparación del gestor y el de inicio de evaluación del monitor.

Condiciones terminales, con esta prioridad si coinciden:

1. `colision`: distancia mínima desde el centro del robot a los extremos
   de todos los rayos válidos del escaneo completo menor a 0,13 m.
2. `meta`: distancia a la meta menor a 0,15 m.
3. `tiempo_agotado`: 300 pasos de evaluación.

El criterio de colisión es el umbral de navegación del proyecto, no una
medición de contacto físico. Se tienen en cuenta los rayos traseros y el
desplazamiento del sensor (-0,032 m en X en esta copia del Burger).
Los parámetros `lidar_x`, `lidar_y` y `lidar_yaw` permiten adaptar esa
transformación si se modifica el modelo. El monitor espera el frame
`base_scan`.

La copia WSL del modelo tiene alcance mínimo LiDAR de 0,01 m para poder
evaluar obstáculos cercanos desde el centro, incluidas las direcciones
traseras. Las visuales del propio robot usan `visibility_flags=2` y el
LiDAR `visibility_mask=1`, para evitar que detecte su carcasa. Las paredes
y cilindros siguen siendo visibles para el sensor; las colisiones físicas
no cambian. El modelo de Windows no se modifica.

Al terminar, el monitor publica `false` en `/model/Kairo/enable`, que
pone a cero la velocidad objetivo y hace que DiffDrive ignore nuevas
órdenes hasta que el gestor vuelva a habilitarlo. No publica en
`/cmd_vel`, de modo que no bloquea la comprobación de publicadores que
hace el gestor. La parada se solicita de inmediato; la desaceleración
física sigue los límites del plugin. El resultado indica
`parada_solicitada`, no una confirmación de contacto o frenado instantáneo.

Los controladores deben esperar `/kairo/episodio_activo=true` antes de
actuar, y detenerse al recibir `false`. Así los tres enfoques comparten
el mismo comienzo de evaluación. Este tópico es `std_msgs/msg/Bool` con
durabilidad transient local. La preparación del escenario no ejecuta una
política: con el robot quieto, normalmente el episodio termina por tiempo.

Para etiquetar las pruebas por método:

```bash
ros2 launch kairo_control kairo.launch.py metodo:=manual
```

También se puede cambiar `metodo` antes de aplicar el próximo episodio:

```bash
ros2 param set /monitor_episodios metodo difuso_continuo
```

El método se fija al armar cada ejecución. Se admiten letras, números,
guion y guion bajo, por ejemplo `astar_perfecto`, `astar_desactualizado`,
`difuso_continuo`, `difuso_discreto` y `dqn`.

Archivos por ejecución:

```text
resultados/wsl/evaluaciones/<metodo>/<ejecucion_id>/
  resultado.json
  trayectoria.csv
  decisiones.csv
```

El JSON registra semilla, episodio, método, razón de fin, éxito,
colisión, duración simulada, pasos, longitud de trayectoria, distancia
final, mínimo del LiDAR en ambos orígenes y una copia del escenario.
La trayectoria se acumula con la odometría transformada al mundo y se
guarda con sus tiempos. Las decisiones se registran a 5 Hz de tiempo
simulado (incluida una muestra inicial en el paso 0). Se registra
`pasos_sin_registro` si se saltan ciclos. El tiempo real de detección
simulada se conserva además de la duración nominal, limitada a 60 s
cuando se agota el tiempo.

Cada aplicación del gestor genera un identificador distinto, incluso al
repetir semilla y episodio. Esto conserva evaluaciones anteriores. Un
monitor reiniciado no vuelve a evaluar un identificador que ya tiene
resultado en el directorio del mismo método.

`interrumpido_por_reinicio`, `escenario_modificado`, `escenario_invalido`,
`datos_no_disponibles`, `reloj_reiniciado` y `monitor_interrumpido` se
guardan como `episodio_valido=false`: no se deben contar como colisiones
ni como fracasos del controlador en la tabla comparativa. Durante la
transición del gestor no se manda una parada adicional que compita con
el reinicio. Datos perdidos o inválidos fuera de esa transición sí
solicitan la parada.

Se tolera hasta 1 s simulado de antigüedad (`max_edad`) y hasta 0,1 s
entre escaneo y odometría. La preparación dispone de 2 s simulados para
recibir datos (`gracia_inicial`). Un escaneo sin retornos válidos o sin
cobertura angular completa no se interpreta como espacio libre.

El último resultado se publica como JSON en
`/kairo/resultado_episodio` (`std_msgs/msg/String`, transient local).
Los archivos son la fuente persistente para analizar las pruebas.

## Ruido y coherencia con Gymnasium

La copia WSL del LiDAR usa 360 rayos exactos de 1 grado, de 0 a 359 grados.
Los sectores contienen 15 rayos. El ruido interno por rayo del modelo se
desactivó: el ruido de distancias se añade una sola vez, después del mínimo
del sector, en `emulador_sensores`.

El launch configura `sigma_dist=0.01` m, `sigma_pos=0.005` m y
`sigma_yaw=0.01` rad. Los dos últimos añaden ruido gaussiano a la pose
utilizada para construir el estado observado; el monitor y el gestor
siguen trabajando con la odometría original. Son valores iniciales para
simulación y entrenamiento, no mediciones de sensores físicos. El nodo de
estado reinicia su generador de ruido al cargar un escenario diferente.

Para desactivar todo el ruido en una comparación geométrica:

```bash
ros2 launch kairo_control kairo.launch.py \
  sigma_dist:=0.0 sigma_pos:=0.0 sigma_yaw:=0.0
```

Los nodos iniciados individualmente mantienen ruido cero por defecto. Los
valores por defecto del launch coinciden con `KairoEnv` en `entorno_gym`.
La comparación automática de las cinco distancias en tres poses está en
`scripts/prueba_gym_wsl.sh`, y su evidencia se guarda en
`resultados/comparacion_gazebo_gym.json`.

Para trabajar sin evaluación automática:

```bash
ros2 launch kairo_control kairo.launch.py monitor:=false
```

Para iniciar solo el monitor sobre el entorno ya abierto:

```bash
ros2 run kairo_control monitor_episodios --ros-args \
  -p salida:=/mnt/c/ProyectoKairo/resultados/wsl -p metodo:=manual
```

Solo se permite un monitor por directorio de salida. Iniciarlo antes de
aplicar el episodio para que registre la ejecución completa. El archivo
que ya existiera al iniciar se ignora hasta que el gestor aplique un
episodio nuevo; así un launch reiniciado no activa una política sobre el
escenario persistido de otra sesión.

Validación aislada:

```bash
bash /mnt/c/ProyectoKairo/scripts/prueba_monitor_wsl.sh
```

Ejecuta pruebas geométricas y mensajes ROS controlados para verificar los
límites, pausa, interrupción, datos ausentes, retroceso del reloj y
conservación de resultados. Después prueba en Gazebo tres escenarios
controlados: meta inicial, obstáculo dentro del umbral de navegación y
robot quieto durante los 60 s completos. También comprueba que el robot
ignore órdenes de movimiento después de finalizar. Todos los resultados
de estas pruebas se guardan en un directorio temporal.

## Política DQN entrenada

El paquete incluye `agente_dqn`, con inferencia NumPy de la red
7→64→64→5, sin dependencia de PyTorch en ROS. El entrenamiento y los
resultados están documentados en `entorno_gym/DQN.md`.

```bash
ros2 launch kairo_control kairo.launch.py dqn:=true metodo:=dqn
```

La política predeterminada está en `modelos/dqn/politica.npz`; se puede
seleccionar otra con `pesos:=/ruta/politica.npz`. El agente espera el
inicio del monitor, decide con epsilon cero a 5 Hz y deja de publicar
comandos al finalizar. El gestor reconoce al agente DQN y puede pausarlo
por servicio antes de un reinicio. Los demás controladores o teleoperación
deben detenerse si siguen publicando en `/cmd_vel`.

El monitor registra `tiempo_decision_medio_ms` y `tiempo_decision_max_ms`
a partir de `/kairo/tiempo_decision_ms`. El tópico `/kairo/accion_dqn`
permite consultar el índice de acción elegido.
