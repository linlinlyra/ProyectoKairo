# Ensayos de movimiento en Gazebo

DQN y monitor de episodios desactivados. Ensayos independientes,
cada uno con reset y alineación inicial. Zona central sin obstáculos.

| Ensayo | v orden (m/s) | rapidez real (m/s) | w orden (rad/s) | w real (rad/s) | Error posición final (m) | Error yaw final (rad) |
|---|---:|---:|---:|---:|---:|---:|
| cerrado_izquierda | 0.050 | 0.0342 | 1.200 | 0.9605 | 0.0169 | -1.0601 |
| cerrado_derecha | 0.050 | 0.0633 | -1.200 | -1.0773 | 0.1144 | 0.8370 |

La rapidez real se calcula con la longitud de la trayectoria dividida
por tiempo desde 0,5 s para excluir el arranque. Puede incluir vibración.
La velocidad angular es la pendiente de yaw continuo ajustada por mínimos
cuadrados en ese mismo intervalo. Emparejamiento mundo–odom: máximo 30 ms.
No se usan estos ensayos para estimar tasa de éxito de navegación.
