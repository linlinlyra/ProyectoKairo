# Medición de frenado e inversión angular

Se completaron ocho condiciones y una prueba adicional independiente.
El modelo físico y la política no se modificaron. El DQN y el monitor de
navegación estuvieron desactivados; cada condición tuvo reset verificado.
Se mantuvo v=0,05 m/s para aislar el cambio de velocidad angular.

La orden w=0 a esta velocidad es diagnóstica, no una nueva acción del DQN.
Se giró primero a ±1,2 rad/s durante 0,8 o 2 s, y después se ordenó
w=0 o el giro contrario durante 2 s. La prueba adicional amplió a 4 s
la observación del frenado derecho después de girar 2 s.

## Resultados aproximados

| Condición | Tiempo hasta confirmar umbral desde la nueva orden |
|---|---:|
| Frenado izquierdo tras giro de 0,8 s | 0,56 s |
| Frenado derecho tras giro de 0,8 s | 0,71 s |
| Inversión izquierda → derecha tras 0,8 s | 0,90 s |
| Inversión derecha → izquierda tras 0,8 s | 0,79 s |
| Frenado izquierdo tras giro de 2 s | 1,30 s |
| Frenado derecho tras giro de 2 s | No confirmado en 1,96 s observados |
| Inversión izquierda → derecha tras 2 s | 1,17 s |
| Inversión derecha → izquierda tras 2 s | 1,29 s |
| Frenado derecho tras 2 s, prueba adicional | 1,00 s |

Frenado: magnitud de velocidad angular ≤0,1 rad/s durante al menos 0,2 s.
Inversión: velocidad en el nuevo sentido de magnitud ≥0,1 rad/s durante
al menos 0,2 s. No significan velocidad exactamente cero ni llegada a
la nueva velocidad ordenada de 1,2 rad/s.

En el frenado derecho inicial, la velocidad estimada aún era −0,343 rad/s
al final de la observación. En la prueba adicional se confirmó el umbral
antes, pese a una ventana más larga. Esa prueba no continúa la trayectoria
original: tiene otro reset y UUID. Se conservan ambos resultados; no se
reemplaza el resultado lento por el más favorable. La diferencia muestra
la necesidad de considerar variabilidad, sin identificar una causa única.

## Interpretación

El tiempo de frenado/inversión depende del movimiento previo y de la
velocidad real alcanzada, no solo del signo de la siguiente orden. Las
curvas de inversión muestran cambios de velocidad aproximadamente
graduales. Un modelo con aceleración angular limitada es una hipótesis
razonable para probar, además de distinguir aceleración y frenado. Estos
datos no bastan para declarar sus parámetros calibrados o una causa
física única. El modelo anterior de primer orden continúa sin validar
las transiciones entre acciones.

El siguiente paso es ajustar ese candidato con parte de los datos y
comprobarlo en secuencias nuevas, preservando para validación datos que
no se usen para ajustar. También falta tratar respuesta lineal y deriva
odometría antes de un entrenamiento con transferencia fiable.

## Método y límites

La velocidad angular se estima a partir de yaw real continuo mediante
regresión local en una semiventana de 0,15 s, ampliable a 0,25 s si faltan
tres muestras. Los puntos que todavía no tienen tres muestras cercanas
quedan sin estimación y no pueden confirmar el umbral. Las curvas muestran
esas interrupciones. La velocidad previa usa un intervalo que termina
antes del cambio; sus límites se guardan por ensayo en el JSON.

El suavizado usa datos anteriores y posteriores. Los tiempos son
descriptivos, con incertidumbre del orden de la semiventana y de la
separación de muestras; no son latencias exactas del actuador. Hubo
intervalos sin muestras de hasta 0,30 s en el lote original y 0,50 s en
la prueba adicional. No deben interpretarse diferencias pequeñas entre
condiciones como diferencias estadísticas demostradas.

Solo se hizo una ejecución de cada condición inicial y una adicional
del frenado derecho largo. No hay una nueva tasa de éxito de navegación.
Tres pruebas sintéticas pasaron: derivación de giro conocido, detección
sostenida frente a un cruce aislado y rechazo de estimaciones con datos
insuficientes. Se verificaron nueve UUID distintos y hashes de modelo
físico y política sin cambios.

## Evidencia

- `frenado_20261108_093730_pZYYO1/`: ocho ensayos, protocolo, resumen,
  órdenes, muestras CSV, análisis JSON, informe y `frenado_inversion.png`.
- `frenado_20261108_094320_B28HL8/`: prueba adicional con observación larga.
- Los logs conservan incidencias del desarrollo del analizador; no se
  repitió el lote de ocho maniobras para solucionarlas. Se analizaron los
  datos guardados. Un intento previo falló al copiar el protocolo antes
  de iniciar Gazebo (`frenado_20261108_093642_dnxU7g`).

## Reproducir

```bash
bash /mnt/c/ProyectoKairo/scripts/medir_frenado_wsl.sh
```

Para la condición adicional:

```bash
KAIRO_FRENADO_DOMAIN=171 bash /mnt/c/ProyectoKairo/scripts/medir_frenado_wsl.sh \
  /mnt/c/ProyectoKairo/scripts/protocolo_frenado_extendido.json
```

Cada ejecución genera un directorio nuevo. El análisis puede repetirse
sin volver a ejecutar Gazebo con `scripts/analizar_frenado.py DIRECTORIO`.
