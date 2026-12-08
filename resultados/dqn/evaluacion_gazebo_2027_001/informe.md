# Evaluación del DQN en Gazebo y Gymnasium

> **Revisión posterior:** este lote evaluó meta y trayectoria mediante
> odometría. La telemetría de pose real demostró que esa referencia puede
> divergir y producir una falsa llegada a meta. El 50 % siguiente es un
> resultado histórico del monitor anterior, no una tasa de éxito físico
> validada. Conservar como evidencia; repetir con el monitor corregido.

Se evaluaron 20 episodios con semilla geométrica 2027, política greedy y los mismos pesos en ambos entornos.
Gazebo obtuvo 10/20 éxitos (50.0 %); Gymnasium obtuvo 17/20 (85.0 %). La muestra no alcanza el criterio de éxito de al menos 70 %.

## Condiciones

- Política elegida del episodio de entrenamiento 1000, red 7→64→64→5.
- SHA-256 de los pesos: `4b1b3e2db07906db96eb569c55494ff6543b539dcdeb7514a5ca3ceb7269cbfd`.
- Semilla 2027, episodios 1 a 20, sin exploración en ninguna evaluación.
- Arena de 2 x 2 m, seis cilindros, periodo de 0,2 s y máximo de 300 pasos.
- Ruido por defecto: 0,01 m en distancias, 0,005 m en posición y 0,01 rad en yaw observado.
- Cada reset verifica colocación y parada y recalcula la referencia de odometría.
- Los escenarios geométricos son iguales; los generadores de ruido y la dinámica física difieren.

## Métricas

| Métrica | Gymnasium | Gazebo |
|---|---:|---:|
| Éxitos | 17/20 | 10/20 |
| Tasa de éxito | 85.0 % | 50.0 % |
| Colisiones por umbral LiDAR | 3 | 10 |
| Tiempo agotado | 0 | 0 |
| Tiempo medio de todos los episodios (s) | 7.230 | 6.816 |
| Longitud media de todos los episodios (m) | 0.923 | 0.723 |
| Tiempo medio de éxitos (s) | 7.471 | 7.465 |
| Longitud media de éxitos (m) | 0.966 | 0.838 |
| Inferencia media por decisión (ms) | No registrada | 0.4329 |
| Inferencia máxima por decisión (ms) | No registrada | 11.0034 |

La latencia media de Gazebo está ponderada por el número de decisiones de cada episodio. Los tiempos de navegación son simulados. Las longitudes de Gazebo se obtienen de la odometría alineada al mundo.

## Correspondencia por episodio

| Episodio | Gymnasium | Gazebo | Tiempo Gym (s) | Tiempo Gazebo (s) | Longitud Gym (m) | Longitud Gazebo (m) |
|---:|---|---|---:|---:|---:|---:|
| 1 | meta | meta | 6.200 | 7.403 | 0.710 | 0.733 |
| 2 | meta | meta | 8.200 | 9.004 | 1.230 | 1.249 |
| 3 | meta | meta | 5.000 | 6.203 | 0.730 | 0.754 |
| 4 | meta | colision | 7.000 | 4.202 | 0.990 | 0.354 |
| 5 | meta | meta | 9.600 | 9.602 | 1.040 | 1.094 |
| 6 | meta | meta | 4.400 | 5.206 | 0.580 | 0.564 |
| 7 | colision | colision | 7.000 | 9.413 | 0.990 | 1.102 |
| 8 | meta | meta | 6.000 | 7.000 | 0.760 | 0.734 |
| 9 | meta | colision | 8.800 | 7.609 | 1.200 | 0.664 |
| 10 | colision | colision | 7.800 | 2.201 | 0.710 | 0.079 |
| 11 | meta | meta | 3.800 | 5.001 | 0.510 | 0.554 |
| 12 | meta | colision | 11.400 | 8.408 | 1.510 | 0.939 |
| 13 | meta | meta | 10.600 | 9.813 | 1.130 | 1.123 |
| 14 | colision | colision | 2.800 | 3.202 | 0.320 | 0.204 |
| 15 | meta | meta | 6.000 | 7.606 | 0.760 | 0.799 |
| 16 | meta | meta | 6.800 | 7.812 | 0.780 | 0.774 |
| 17 | meta | colision | 11.400 | 10.803 | 1.650 | 1.386 |
| 18 | meta | colision | 6.200 | 2.212 | 0.790 | 0.079 |
| 19 | meta | colision | 6.600 | 6.407 | 0.770 | 0.624 |
| 20 | meta | colision | 9.000 | 7.210 | 1.290 | 0.640 |

## Interpretación

La diferencia Gymnasium menos Gazebo es de 35.0 puntos porcentuales de éxito. 
El entorno rápido usa cinemática ideal y Gazebo añade aceleración limitada, contactos y posibles deslizamientos. Los resultados describen esta muestra de 20 escenarios; no atribuyen por sí solos una causa concreta a cada fallo.

La edad de los escaneos usados por el monitor fue de 0.034 s de media, 0.208 s en el percentil 95 y 0.221 s como máximo. Esta edad incluye la adquisición y entrega del LiDAR; no equivale al tiempo de inferencia de la red. Su presencia es una diferencia medible respecto al paso instantáneo del entorno rápido, sin demostrar por sí sola causalidad de los fallos.

Resultados pareados (Gymnasium → Gazebo):
- colision → colision: 3 episodios.
- meta → colision: 7 episodios.
- meta → meta: 10 episodios.

## Integridad y alcance

Se registraron 0 incidencias o intentos inválidos de infraestructura. Se conservan en `progreso.json` y `resumen.json` y no se cuentan como fallos de la política. Las colisiones y los tiempos agotados válidos se cuentan una sola vez y no se repiten para mejorar la tasa.
El resultado es únicamente del DQN. La comparación de cinco casos con A* perfecto, A* desactualizado, difuso continuo y difuso discretizado sigue pendiente.

## Evidencia

- `politica_evaluada.npz`: pesos fijos de este lote.
- `evaluacion_gym.json`: referencia del entorno rápido.
- `episodios.csv` y `comparacion_gym_gazebo.csv`: métricas y comparación pareada.
- `simulacion/evaluaciones/dqn/<ejecucion_id>/`: JSON, trayectoria y decisiones de cada ejecución.
- `progreso.json`: punto de reanudación y registro de incidencias.
- `comparacion.png`: figura del lote.
