# Entorno Gymnasium de Kairo

Entorno 2D para entrenar el DQN y evaluar agentes antes de transferirlos a
Gazebo. Funciona con CPU, sin ROS 2 ni Gazebo. Reproduce la arena de 2 x 2 m,
los seis cilindros de radio 0,075 m, el generador de escenarios, los cinco
sensores, el estado de siete valores y las cinco acciones del proyecto.

## Ejecutar en el WSL configurado

El entorno virtual instalado por Codex está en `~/kairo_gym_venv`:

```bash
source ~/kairo_gym_venv/bin/activate
python -m kairo_gym.demo --episodios 20 --seed 42 \
  --salida /mnt/c/ProyectoKairo/resultados/gym_prueba_aleatoria.json
```

La demo usa una política aleatoria y registra resultados y velocidad de
ejecución. Sirve para comprobar la infraestructura; el entrenamiento del
DQN y su despliegue ROS están implementados y documentados en [DQN.md](DQN.md).

El código que se edita está en `C:\ProyectoKairo\entorno_gym`. La instalación
se construye desde una copia en `~/kairo_gym_src`, evitando problemas de
metadatos al construir paquetes Python en `/mnt/c`. Después de cambiar el
código, actualizar la copia y la instalación con:

```bash
bash /mnt/c/ProyectoKairo/scripts/preparar_gym_wsl.sh
```

El script mantiene las dependencias en el entorno virtual, utiliza el
NumPy del sistema y no modifica el Python de ROS 2. Si falta pip, usa la
aplicación oficial de pip para instalarlo dentro del entorno virtual.
Las versiones verificadas están en `requirements-tested.txt`.

## Usar desde Python

```python
import gymnasium as gym
import kairo_gym

env = gym.make("KairoNavigation-v0")
obs, info = env.reset(
    seed=42,
    options={"semilla_escenario": 42, "episodio": 1},
)

for _ in range(300):
    action = env.action_space.sample()
    obs, reward, terminated, truncated, info = env.step(action)
    if terminated or truncated:
        print(info["resultado"], info["pasos"])
        break
env.close()
```

Para reproducir también el muestreo aleatorio de acciones, usar
`env.action_space.seed(42)`. El agente debe decidir únicamente con `obs`;
`info` contiene datos de diagnóstico, incluidas poses reales.

`reset(seed=42)` reproduce el mismo escenario y ruido. Con
`reset(options={"semilla_escenario": 42, "episodio": k})` se conserva la
geometría del episodio k; la semilla de `reset` controla el ruido. Llamar a
`reset()` sin semilla ni opciones genera escenarios nuevos con el generador
aleatorio del entorno. También se admite un manifiesto de Gazebo:

```python
import json
from kairo_gym import KairoEnv

scenario = json.load(open("escenario_actual.json", encoding="utf-8"))
env = KairoEnv(sigma_dist=0, sigma_pos=0, sigma_yaw=0)
obs, info = env.reset(seed=42, options={"escenario": scenario})
```

El manifiesto define las posiciones colocadas. Para una comparación de
sensores precisa tras el asentamiento físico, sustituir `robot.x`, `y` y
`yaw_rad` por la pose global medida en el instante del escaneo. El script
de comparación hace esta sincronización.

## Estado y acciones

Observación `float32`, forma `(7,)`:

```text
[r0/2, r1/2, r2/2, r3/2, r4/2, distancia_meta/2.83, angulo_meta/pi]
```

Las seis primeras componentes están en [0, 1]; la última en [-1, 1],
positiva hacia la izquierda. El estado observado usa la pose con ruido;
el progreso, las colisiones y las métricas usan la pose real del simulador.

Cada acción se mantiene durante 0,2 s:

| Acción | v en m/s | omega en rad/s |
|---|---:|---:|
| 0 Adelante | 0,15 | 0 |
| 1 Izquierda suave | 0,15 | +0,5 |
| 2 Izquierda fuerte | 0,05 | +1,2 |
| 3 Derecha suave | 0,15 | -0,5 |
| 4 Derecha fuerte | 0,05 | -1,2 |

Se integra exactamente el arco de la cinemática diferencial, con velocidad
constante durante el paso. La longitud acumulada es la longitud del arco,
no la cuerda entre sus extremos.

## Sensores y ruido

Se calculan 360 rayos de resolución exacta de 1 grado, con origen en
(-0,032 m, 0) respecto al centro cinemático. Los cinco sectores contienen
15 rayos cada uno, centrados en +70, +35, 0, -35 y -70 grados. Se toma el
mínimo de cada sector y se recorta a 2 m; después se agrega el ruido de
distancia. Para colisiones se usa el escaneo completo sin ese ruido
posterior, midiendo los extremos de los rayos desde el centro del robot.

Parámetros iniciales de ruido, iguales a los del launch ROS actualizado:

| Parámetro | Valor por defecto | Unidad |
|---|---:|---|
| sigma_dist | 0,01 | m, por sector |
| sigma_pos | 0,005 | m, por coordenada observada |
| sigma_yaw | 0,01 | rad, orientación observada |

Son valores iniciales de simulación, no mediciones del hardware real.
Las distribuciones son gaussianas independientes. Distancias y estado se
recortan a sus intervalos válidos. Ambos entornos permiten desactivarlas.
Las secuencias de ruido son reproducibles dentro de cada implementación;
ROS y Gymnasium usan generadores distintos y no producen necesariamente
las mismas muestras gaussianas.

El modelo WSL ahora tiene exactamente 1 grado por rayo y ruido interno del
LiDAR desactivado. El emulador añade el ruido tras el mínimo del sector,
evitando dos fuentes de ruido superpuestas. El nodo de estado puede añadir
ruido a la pose observada. Los nodos iniciados individualmente conservan
ruido cero por defecto; el launch activa los valores de la tabla.

## Recompensa y fin de episodio

Los componentes se suman en cada paso, incluidos los terminales:

| Componente | Recompensa |
|---|---:|
| Meta a menos de 0,15 m | +100 |
| Colisión a menos de 0,13 m del centro | -150 |
| Cada paso | -0,05 |
| Progreso hacia la meta | 20 × (distancia anterior − distancia actual), en metros |
| min(r1, r2, r3) < 0,20 m | -0,2 |

La prioridad es colisión, meta y límite de tiempo. Meta y colisión devuelven
`terminated=True`; agotar 300 pasos devuelve `truncated=True` y
`terminated=False`. En el DQN debe conservarse esta distinción al construir
el objetivo de Bellman. Avanzar recto 3 cm hacia la meta, lejos de
obstáculos, produce +0,55 por paso, como exige el enunciado.

Después de terminar es necesario llamar de nuevo a `reset`. Acciones fuera
de 0..4, escenarios incompletos y posiciones iniciales en colisión generan
errores explícitos.

## Validación

```bash
bash /mnt/c/ProyectoKairo/scripts/prueba_gym_wsl.sh
```

Ejecuta el comprobador oficial de Gymnasium y pruebas de cinemática,
recompensa, terminación, límite de tiempo, reproducibilidad, sensores y
compatibilidad del generador con ROS. Después corre 20 episodios aleatorios
y compara Gazebo y Gymnasium en tres posiciones, sin ruido y en una
partición aislada. El criterio es una diferencia menor a 3 cm en cada uno
de los cinco sensores.

Se guardan `resultados/gym_prueba_aleatoria.json` y
`resultados/comparacion_gazebo_gym.json`. El segundo incluye las poses
sincronizadas, los 15 errores de distancia y los vectores de estado.

El generador portable de `kairo_gym/escenarios.py` es una copia del módulo
puro de ROS. Una prueba compara los escenarios de ambas versiones. Si se
cambia la generación de geometría, actualizar ambas copias.

Para ver una imagen del entorno en un notebook:

```python
from PIL import Image
from kairo_gym import KairoEnv

env = KairoEnv(render_mode="rgb_array")
env.reset(seed=42)
display(Image.fromarray(env.render()))
```

`render()` devuelve un array RGB de 512 x 512 y no abre ventanas. Pillow
solo es necesario para este ejemplo de visualización, no para entrenar.

## Windows y Google Colab

La carpeta `entorno_gym` es autónoma. Con Python 3.10 o superior y pip:

```bash
python -m pip install /ruta/a/entorno_gym
python -m kairo_gym.demo --episodios 20 --seed 42
```

En Colab, subir o montar esa carpeta y ejecutar, por ejemplo:

```python
%pip install /content/entorno_gym
```

## Límites del modelo rápido

Se reproducen geometría, rayos, estado, acciones, periodo y recompensa.
La dinámica es cinemática: no simula inercia, aceleración limitada,
deslizamiento, asentamiento vertical ni contactos de Gazebo. La validación
de sensores en poses estáticas no demuestra trayectorias idénticas.
La evaluación final del DQN debe seguir haciéndose en Gazebo para medir
esta brecha y decidir si hace falta ajuste fino o aleatorización adicional.

Referencias de la interfaz: [entornos personalizados de Gymnasium](https://gymnasium.farama.org/introduction/create_custom_env/)
y [contrato de reset y step](https://gymnasium.farama.org/api/env/).
