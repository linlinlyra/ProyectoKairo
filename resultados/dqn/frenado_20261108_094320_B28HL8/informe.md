# Frenado e inversión angular

1 ensayos con reset independiente y velocidad lineal constante de
0,05 m/s. Las permanencias y ventanas posteriores se conservan en
`protocolo.json`. No hay parada entre segmentos.
w=0 con v=0,05 es una orden diagnóstica; no modifica las cinco acciones DQN.

| Ensayo | ω real antes (rad/s) | Tiempo hasta umbral (s) | ω final estimada (rad/s) |
|---|---:|---:|---:|
| frenado_derecha_2p0_extendido | -1.200 | 1.003 | -0.000 |

|w real| <=0.1 rad/s durante al menos 0.2 s.
w real en nuevo sentido con magnitud >=0.1 rad/s durante al menos 0.2 s.

Los tiempos se miden desde la publicación de la nueva orden, usando
reloj simulado. La velocidad se estima con regresión local del yaw real.
El suavizado usa datos anteriores y posteriores: estos tiempos son
descriptivos, con incertidumbre de al menos el orden de la semiventana,
y no latencias exactas del actuador. «No observado» significa que no
se confirmó el umbral dentro de la ventana registrada.

Donde faltan tres muestras en la ventana de derivación no se estima
velocidad: la curva queda interrumpida y esos puntos no pueden confirmar
un umbral. Se guardan recuentos válidos y el instante de la estimación final.

Una ejecución por condición. No se ajustaron pesos ni parámetros físicos,
y estos ensayos no estiman la tasa de éxito de navegación.
