# Frenado e inversión angular

Ocho ensayos con reset independiente y velocidad lineal constante de
0,05 m/s. Tras girar durante 0,8 o 2 s, se ordena w=0 o se invierte
a +/-1,2 rad/s durante otros 2 s. No hay parada entre segmentos.
w=0 con v=0,05 es una orden diagnóstica; no modifica las cinco acciones DQN.

| Ensayo | ω real antes (rad/s) | Tiempo hasta umbral (s) | ω final estimada (rad/s) |
|---|---:|---:|---:|
| frenado_izquierda_0p8 | 0.500 | 0.559 | -0.000 |
| frenado_derecha_0p8 | -0.668 | 0.705 | 0.000 |
| inversion_izquierda_0p8 | 0.485 | 0.901 | -1.040 |
| inversion_derecha_0p8 | -0.710 | 0.789 | 1.101 |
| frenado_izquierda_2p0 | 0.960 | 1.304 | 0.000 |
| frenado_derecha_2p0 | -1.130 | No observado | -0.343 |
| inversion_izquierda_2p0 | 1.061 | 1.174 | -0.876 |
| inversion_derecha_2p0 | -1.193 | 1.291 | 0.885 |

|w real| <=0.1 rad/s durante al menos 0.2 s.
w real en nuevo sentido con magnitud >=0.1 rad/s durante al menos 0.2 s.

Los tiempos se miden desde la publicación de la nueva orden, usando
reloj simulado. La velocidad se estima con regresión local del yaw real.
El suavizado usa datos anteriores y posteriores: estos tiempos son
descriptivos, con incertidumbre de al menos el orden de la semiventana,
y no latencias exactas del actuador. «No observado» significa que no
se confirmó el umbral dentro de los dos segundos registrados.

Donde faltan tres muestras en la ventana de derivación no se estima
velocidad: la curva queda interrumpida y esos puntos no pueden confirmar
un umbral. Se guardan recuentos válidos y el instante de la estimación final.

Una ejecución por condición. No se ajustaron pesos ni parámetros físicos,
y estos ensayos no estiman la tasa de éxito de navegación.
