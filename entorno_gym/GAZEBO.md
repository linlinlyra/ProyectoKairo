# Entorno Gymnasium conectado a Gazebo

`kairo_gym.gazebo_env.GazeboKairoEnv` ejecuta las acciones en la física
de Gazebo Jetty mediante ROS 2. Su importación requiere ROS cargado.
El entorno rápido original sigue disponible por separado.

## Contrato

- Siete observaciones `float32`, mismo orden y normalización de la política.
- Cinco acciones originales; 200 iteraciones de física de 1 ms por acción.
- Gazebo queda pausado entre decisiones; el movimiento físico se conserva
  entre acciones, sin forzar parada salvo al terminar o cerrar.
- Observaciones de `/scan` y `/odom`, con referencia mundo–odom recalibrada.
  Ruido: distancias 0,01 m, posición 0,005 m, yaw 0,01 rad.
- Pose real solo para recompensa, trayectoria y evaluación, nunca en la
  entrada de la red. Colisión por LiDAR completo al centro <0,13 m;
  meta <0,15 m; prioridad a colisión; máximo 300 pasos.
- Recompensa: terminal +100/−150, paso −0,05, progreso 20Δdistancia y
  penalización frontal −0,2 cuando corresponda.
- `terminated` para meta/colisión; `truncated` para límite de pasos.
  El DQN recibe solo `terminated` para decidir si hace bootstrap.
- Fallos de ROS, reloj o adquisición generan excepción y solicitan parada;
  no se cuentan como colisión ni timeout válido del agente.

## Sincronización

Se entrega la orden al bridge mientras el mundo está pausado y se solicita
`ControlWorld.multi_step=200`. Se comprueba avance de 0,2 s simulados,
con tolerancia de 2 ms. Se exige un scan nuevo, odometría a ≤50 ms y
pose real a ≤60 ms del scan. La edad del scan se registra y limita a 0,22 s.

La observación usa las mismas funciones de sectorización y normalización
que ROS. Se construye directamente desde scan/odom para evitar depender
de temporizadores de estado con el mundo pausado. La fase del LiDAR puede
hacer que el scan preceda al final de la acción; recompensa y finales usan
pose real alineada con el scan. El entrenamiento pausado no reproduce
toda la latencia del despliegue continuo: después hay que evaluar la
política con el agente ROS y el monitor real en tiempo continuo.

## Sesión exclusiva y prueba

Requiere una sesión propia con `monitor:=false dqn:=false`, dominio ROS
y partición Gazebo exclusivos. El gestor rechaza otros publicadores de
`/cmd_vel`. No conectar a teleoperación ni a otra evaluación simultánea.

```bash
bash /mnt/c/ProyectoKairo/scripts/prueba_entorno_gazebo_wsl.sh
```

El script carga ROS y el workspace, conserva sus rutas de Python y
antepone el código actual de `entorno_gym` y `kairo_control`. Usa
`~/kairo_gym_venv`, inicia la sesión y cierra sus procesos.

## Preparación del ajuste fino

`kairo_gym.warm_start.warm_start(agent, politica_npz)` copia los pesos
a las redes online y objetivo de un agente nuevo. Rechaza agentes con
transiciones o actualizaciones previas. Optimizador y replay son nuevos:
no se mezclan transiciones de la cinemática ideal con Gazebo.

Flujo para el entrenador, con ROS/Gazebo ya iniciado:

```python
from kairo_gym.dqn import DQNAgent
from kairo_gym.gazebo_env import GazeboKairoEnv
from kairo_gym.warm_start import warm_start

agent = DQNAgent()
warm_start(agent, '/mnt/c/ProyectoKairo/modelos/dqn/politica.npz')
env = GazeboKairoEnv('/mnt/c/ProyectoKairo/resultados/dqn/ajuste_fino/episodios')
try:
    state, info = env.reset(seed=4060, options={'semilla_escenario': 4060, 'episodio': 1})
    while True:
        action = agent.act(state, epsilon=.1)
        next_state, reward, terminated, truncated, info = env.step(action)
        agent.observe(state, action, reward, next_state, terminated)
        state = next_state
        if terminated or truncated:
            break
finally:
    env.close()
```

Este ejemplo ilustra la conexión; no sustituye un entrenador con
checkpoints, reanudación, validación y registro de configuración.

## Verificación realizada

Resultados en `resultados/dqn/entorno_gazebo_20261108_104231_wbBbW9/`:

- Dos pruebas unitarias: recompensas/prioridades/finales y equivalencia
  NumPy–PyTorch tras cargar la política, con optimizador y replay nuevos.
- Cinco acciones ejecutadas y cinco transiciones reales en replay; cero
  actualizaciones del optimizador (minibatch de 64 no completado).
- Cuatro resets con UUID distintos. Meta en dos pasos a 0,12791 m;
  colisión en dos pasos a 0,11846 m del obstáculo respecto al centro.
- Límite de pasos: contador fijado en 299 y un paso real para comprobar
  `truncated=True`. Prueba de borde, no episodio completo de 60 s.
- Los cinco primeros pasos avanzaron 0,2 s simulados. Media de pared
  0,55 s/paso y edad máxima de scan 0,128 s: muestra corta, no benchmark.
- Política y modelo físico conservan sus hashes originales.

`verificacion.json` conserva observaciones, recompensas, referencias
reales, sellos, latencias y finales. `pasos_acciones.json` guarda los
cinco pasos iniciales. El primer intento se conserva aparte: falló una
suposición de la prueba que exigía meta en un solo paso; se permitió
después el avance físico necesario, sin cambiar criterios ni recompensas.

La prueba funcional no ejecutó entrenamiento ni obtuvo una tasa de éxito.
El entrenador posterior con checkpoints y piloto se describe en
`AJUSTE_GAZEBO.md`; guarda sus salidas aparte de la política publicada.
