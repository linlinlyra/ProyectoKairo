# Ensayos de movimiento en Gazebo

DQN y monitor de episodios desactivados. Ensayos independientes,
cada uno con reset y alineación inicial. Zona central sin obstáculos.

| Ensayo | v orden (m/s) | rapidez real (m/s) | w orden (rad/s) | w real (rad/s) | Error posición final (m) | Error yaw final (rad) |
|---|---:|---:|---:|---:|---:|---:|
| recto_x | 0.150 | 0.1500 | 0.000 | 0.0000 | 0.0002 | -0.0000 |
| recto_y | 0.150 | 0.1480 | 0.000 | -0.0000 | 0.0049 | 0.0000 |
| giro_izquierda | 0.000 | 0.0220 | 1.200 | 0.8983 | 0.0618 | -0.8947 |
| giro_derecha | 0.000 | 0.0152 | -1.200 | -0.9494 | 0.0528 | 0.8353 |
| arco_izquierda | 0.150 | 0.1429 | 0.500 | 0.4997 | 0.0651 | -0.1784 |
| arco_derecha | 0.150 | 0.1518 | -0.500 | -0.5000 | 0.0475 | 0.0974 |

La rapidez real se calcula con la longitud de la trayectoria dividida
por tiempo desde 0,5 s para excluir el arranque. Puede incluir vibración.
La velocidad angular es la pendiente de yaw continuo ajustada por mínimos
cuadrados en ese mismo intervalo. Emparejamiento mundo–odom: máximo 30 ms.
No se usan estos ensayos para estimar tasa de éxito de navegación.
