# DQN de navegación de Kairo

El agente se entrenó durante 1.500 episodios en CPU. La política elegida
por validación corresponde al episodio 1.000: obtuvo 18/20 éxitos en
validación y 17/20 (85 %) en una prueba Gymnasium con otra semilla.
En el lote posterior de 20 episodios de Gazebo obtuvo 6/20 metas usando
odometría de ruedas y la lectura LiDAR original. Ese resultado no alcanza
el 70 % solicitado para la entrega final. La evidencia de los primeros
300 episodios se incluye en el Avance 2; su evaluación difusa usa condiciones
de localización distintas, por lo que no constituye una comparación directa
con aquel lote DQN. La comparación final de métodos sigue pendiente.

## Ejecutar en Gazebo

Cerrar instancias anteriores del launch. En Ubuntu:

```bash
source /opt/ros/lyrical/setup.bash
source ~/kairo_ws/install/setup.bash
ros2 launch kairo_control kairo.launch.py dqn:=true metodo:=dqn
```

En otra terminal:

```bash
source /opt/ros/lyrical/setup.bash
source ~/kairo_ws/install/setup.bash
ros2 run kairo_control gestor_episodios --seed 42 --episodio 1 \
  --salida /mnt/c/ProyectoKairo/resultados/wsl
```

El launch carga `modelos/dqn/politica.npz`. El agente espera el inicio
del monitor, recibe estados nuevos y decide con `argmax Q`, sin
exploración, cada 0,2 s. Al finalizar libera `/cmd_vel`; el monitor
deshabilita el accionamiento. Repetir el comando del gestor con otro
número para cambiar de escenario: el gestor pausa al DQN por servicio
antes de reubicar las entidades y el siguiente episodio reactiva al agente.
Al arrancar, el monitor ignora el manifiesto que ya estuviera guardado:
se debe aplicar un episodio nuevo con el gestor, evitando actuar sobre
datos persistidos de otra sesión de Gazebo.

Para cargar otra política, añadir `pesos:=/ruta/absoluta/politica.npz` al
launch. El agente valida arquitectura, orden del estado, intervalos,
acciones y periodo. La inferencia ROS usa NumPy; no necesita PyTorch.

Se publica el índice de acción en `/kairo/accion_dqn` y la latencia de
inferencia en `/kairo/tiempo_decision_ms`. El monitor guarda la media y el
máximo por episodio. Estados inválidos o de más de 0,6 s simulados sin
actualizar provocan una orden de velocidad cero.

## Algoritmo e hiperparámetros

| Parámetro | Valor |
|---|---:|
| Red Q | 7 → Linear(64) → ReLU → Linear(64) → ReLU → Linear(5) |
| Parámetros entrenables | 4.997 |
| Memoria de experiencia | 20.000 transiciones |
| Lote | 64, uniforme sin reemplazo dentro del lote |
| Red objetivo | Copia completa cada 500 pasos del entorno |
| gamma | 0,99 |
| Epsilon | Inicial 1,0; max(0,05; 0,995 × epsilon) por episodio |
| Pérdida | Huber, SmoothL1Loss con beta 1 |
| Optimizador | Adam, learning rate 0,001 |
| Recorte de gradiente | Norma máxima 10 |
| Hilos de PyTorch | 1 para esta red pequeña |

Adam, learning rate y recorte de gradiente son decisiones complementarias
al enunciado. Se aprende después de cada transición cuando hay al menos
64 muestras. Se mantiene la recompensa del entorno validado.

```text
y = recompensa + gamma × (1 - terminal) × max_a Q_objetivo(siguiente_estado, a)
```

Meta y colisión son terminales. Agotar los 300 pasos es una truncación
de Gymnasium y conserva el término de bootstrap. El entrenamiento usa
los ruidos por defecto del entorno: 0,01 m en distancias, 0,005 m en
posición y 0,01 rad en yaw.

## Resultados y separación de datos

- Entrenamiento: semilla geométrica 42, episodios 1 a 1.500.
- Validación: semilla 2026, episodios 1 a 20, epsilon cero cada 100 episodios.
- Prueba final: semilla 2027, episodios 1 a 20, usada al terminar.

Se elige la política por éxito de validación y, en caso de empate,
recompensa media de validación. La prueba final no interviene en la
selección. Una política aleatoria obtuvo 0/20 en los mismos escenarios
de prueba, frente a 17/20 del DQN. La recompensa media fue 77,17 para el
DQN y -155,14 para la referencia aleatoria.

El aprendizaje no fue monótono: la validación bajó después de algunos
puntos altos. La política del episodio 1.000 obtuvo el mejor resultado
de validación (90 %), mientras que la del 1.500 obtuvo 60 %. Por eso se
conservó la mejor política. Un entrenamiento y 20 episodios constituyen
evidencia inicial; la prueba física de Gazebo sigue siendo necesaria.

En Gazebo, la política entrenada resolvió el episodio 1 de la semilla 42
en 20 pasos, unos 4 s simulados, y recorrió aproximadamente 0,50 m. Fue
una prueba funcional de un escenario de entrenamiento, no una estimación
de tasa de éxito. El resultado está en
`resultados/dqn/prueba_funcional_gazebo.json`.

## Archivos guardados

Directorio: `C:\ProyectoKairo\resultados\dqn\entrenamiento_001`.

| Archivo | Contenido |
|---|---|
| configuracion.json | Hiperparámetros y versiones efectivas |
| historial.csv | Recompensa, epsilon, pérdida y resultado de cada episodio |
| validacion.csv | Validaciones cada 100 episodios |
| curvas.png | Recompensa y media móvil de 50, epsilon, éxito por bloques de 100 y pérdida |
| curvas_0300.png | Evidencia de los primeros 300 episodios |
| checkpoint_actual.pt | Red online, red objetivo, optimizador, replay, RNG e historial |
| checkpoint_0300.pt | Copia del entrenamiento al llegar a 300 |
| politica_actual.npz | Pesos del episodio 1.500 |
| politica_mejor.npz | Política elegida por validación, episodio 1.000 |
| politica_0300.npz | Política del avance de 300 episodios |
| evaluacion_gym.json | Prueba final y referencia aleatoria |
| estado.json | Progreso y estado de ejecución |

La mejor política también está en `modelos/dqn/politica.npz`. El log está
en `resultados/dqn/entrenamiento_001.log`. Los checkpoints completos se
guardan cada 100 episodios, con una copia especial al llegar a 300.

## Entrenar o continuar

Para una ejecución nueva:

```bash
source ~/kairo_gym_venv/bin/activate
python -m kairo_gym.train --episodios 1500 --seed 42 \
  --salida /mnt/c/ProyectoKairo/resultados/dqn/entrenamiento_002
```

El programa rechaza directorios con resultados existentes. Para copiar
automáticamente la política elegida a la ubicación usada por ROS, añadir:

```text
--publicar /mnt/c/ProyectoKairo/modelos/dqn/politica.npz
```

Esa copia se hace cuando termina la ejecución. Para continuar la ejecución
actual hasta un total de 3.000 episodios:

```bash
python -m kairo_gym.train --episodios 3000 \
  --salida /mnt/c/ProyectoKairo/resultados/dqn/entrenamiento_001 \
  --reanudar /mnt/c/ProyectoKairo/resultados/dqn/entrenamiento_001/checkpoint_actual.pt
```

Conservar el directorio completo, incluida `politica_mejor.npz`, al mover
el entrenamiento. No se permite cargar un checkpoint antiguo sobre un
historial posterior. `checkpoint_0300.pt` queda como evidencia del avance.
Ctrl+C solicita guardar al terminar el episodio actual. Se conservan
replay, optimizador y RNG para continuar. Ante un error dentro de un
episodio, usar el último checkpoint completo anterior. La reproducción
exacta se probó en la misma CPU; cambiar de backend puede alterar los
resultados numéricos.

## Reevaluar en Gymnasium

```bash
python -m kairo_gym.evaluate \
  /mnt/c/ProyectoKairo/modelos/dqn/politica.npz \
  --episodios 20 --seed 2027 \
  --salida /mnt/c/ProyectoKairo/resultados/dqn/reevaluacion_gym.json
```

Usa epsilon cero y el ruido declarado por la política. No modifica pesos.

## Instalación y Colab

Para actualizar el paquete y sus dependencias CPU en WSL:

```bash
bash /mnt/c/ProyectoKairo/scripts/preparar_dqn_wsl.sh
```

En Colab, después de subir `entorno_gym`:

```python
%pip install "/content/entorno_gym[dqn]"
```

```bash
python -m kairo_gym.train --episodios 1500 --seed 42 --device cuda \
  --salida /content/kairo_dqn
```

Usar `--device cpu` si no hay GPU. Guardar o descargar el directorio
completo antes de cerrar Colab. Aquí se utilizó PyTorch 2.15.0+cpu.

## Pruebas

```bash
bash /mnt/c/ProyectoKairo/scripts/prueba_dqn_wsl.sh
bash /mnt/c/ProyectoKairo/scripts/prueba_agente_dqn_wsl.sh
bash /mnt/c/ProyectoKairo/scripts/prueba_politica_entrenada_wsl.sh
```

Se verifican red, Bellman, epsilon, replay circular, red objetivo,
equivalencia PyTorch/NumPy, checkpoint y protección del historial. Las
pruebas ROS usan una política artificial conocida para verificar inicio,
estados inválidos o antiguos, pausa, liberación de `/cmd_vel` y dos resets.
Esa política solo existe en el directorio temporal de prueba. La última
prueba usa el archivo entrenado real y registra la parada al finalizar.

Referencias: [DQN de PyTorch](https://docs.pytorch.org/tutorials/intermediate/reinforcement_q_learning.html)
y [API de Gymnasium](https://gymnasium.farama.org/api/env/).

## Lote de 20 episodios en Gazebo

Para preparar ajuste fino directamente en la física de Gazebo, consultar
`GAZEBO.md`: entorno Gym–ROS, inicialización desde NPZ y prueba funcional.

La evaluación automatizada se ejecuta con:

```bash
bash /mnt/c/ProyectoKairo/scripts/evaluar_dqn_20_wsl.sh
```

El protocolo y la estructura de resultados se describen en
`resultados/dqn/EVALUACION_GAZEBO.md`. La muestra usa la semilla 2027 y
la misma copia fija de pesos que la evaluación Gymnasium correspondiente.
El resumen y el informe del lote son la referencia para la tasa de éxito
en Gazebo; la prueba funcional de un episodio no la sustituye.
