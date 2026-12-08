# Entrenador de ajuste fino en Gazebo

`kairo_gym.train_gazebo` carga la política publicada como inicialización
de un DQN nuevo y aprende con transiciones de `GazeboKairoEnv`. No utiliza
el modelo angular aproximado ni mezcla replay del entorno ideal.

## Piloto y parámetros

El piloto usa cinco episodios, semilla geométrica 4060, las siete
observaciones, cinco acciones y recompensas originales. Configuración:

- Red 7→64→64→5; 4997 parámetros.
- Adam con learning rate 0,0001, gamma 0,99 y Huber.
- Replay 20000, minibatch 64 y actualización de objetivo cada 500 pasos.
- Epsilon inicial 0,1, multiplicado por 0,995 por episodio y mínimo 0,05.
- Ruido tomado de los metadatos de la política inicial.
- Un checkpoint completo después de cada episodio confirmado.

El learning rate y epsilon inicial son opciones de esta fase de ajuste
fino. El entrenamiento original en el entorno rápido se conserva.

```bash
bash /mnt/c/ProyectoKairo/scripts/ajustar_dqn_gazebo_wsl.sh
```

El script crea una salida nueva, copia política inicial, modelo y mundo,
verifica el checkpoint con una actualización Adam sintética e inicia una
sesión exclusiva con monitor y agente de evaluación desactivados.
Carga ROS y el workspace, mantiene sus rutas de Python y utiliza el
código actual del proyecto con `~/kairo_gym_venv`.

## Guardado y reanudación

Archivos de cada ejecución:

- `configuracion.json`: fase, parámetros, ruido y hashes de entrada.
- `politica_inicial.npz`, `modelo_evaluado.sdf`, `mundo_evaluado.sdf`:
  copias de las entradas de la ejecución.
- `checkpoint_actual.pt`: redes online/objetivo, Adam, replay, contadores,
  RNG de exploración, RNG de replay, RNG Torch e historial confirmado.
- `politica_actual.npz`: pesos de esta ejecución; nunca reemplaza
  `modelos/dqn/politica.npz`. No se presenta como mejor política validada.
- `historial.csv`: episodios, resultados, recompensas, pérdidas y tiempos.
- `transiciones_NNNN.csv`: estados exactos, acciones, recompensas,
  siguientes estados, flags, pérdida y sellos de adquisición por episodio.
- `estado.json`: progreso, finalización o motivo de interrupción.
- `verificacion_checkpoint.json`: comprobación exacta de restauración.

```bash
bash /mnt/c/ProyectoKairo/scripts/ajustar_dqn_gazebo_wsl.sh RUTA_EJECUCION 5
```

El segundo argumento es el total objetivo, no episodios adicionales.
Si existe configuración, el script reanuda y comprueba que el modelo y
el mundo siguen iguales. El entrenador también verifica los hashes de
entradas y todos los parámetros de la fase; rechaza mezclas de ejecución.
Un bloqueo de archivo impide dos entrenadores sobre la misma salida.

El checkpoint es la fuente de verdad: al reanudar se reconstruye el CSV
desde su historial. Si se interrumpe un episodio, sus transiciones quedan
en un archivo separado y no se consideran un episodio confirmado. Se
vuelve al checkpoint anterior, incluido su optimizador y replay. La
física de una ejecución interrumpida no se restaura; el episodio se
reinicia. No se promete reproducción exacta de trayectorias de Gazebo.

Al terminar, se compara la restauración con el agente en memoria: ambas
redes, estado Adam, contadores, todos los arrays del replay y RNG. Dos
restauraciones deben producir también el mismo siguiente minibatch.

## Sensores en física pausada

El entorno de entrenamiento usa colas ROS de profundidad 1000 para
conservar las ráfagas de reloj, odometría y poses generadas por cada
avance de física. El gestor original mantiene sus QoS por defecto para
las demás aplicaciones. No se modifican umbrales ni geometría.

Los fallos de adquisición se propagan como errores de infraestructura,
con diagnóstico de sellos; no se convierten en colisiones o timeouts del
agente. La política continúa usando únicamente scan y odometría como
observación. La pose real se reserva a recompensa y evaluación.

## Cómo interpretar el piloto

El primer piloto completado, su auditoría y la prueba de reanudación
se describen en `resultados/dqn/PILOTO_AJUSTE_GAZEBO.md`.

Los resultados de los cinco episodios son de entrenamiento con
exploración. No son una evaluación independiente ni demuestran el 70 %
exigido por el proyecto. El fichero `politica_actual.npz` solo es una
candidata. Después corresponde compararla con la política original en
escenarios separados, con epsilon cero y monitor de pose real, incluyendo
evaluación con el agente ROS en tiempo continuo.
