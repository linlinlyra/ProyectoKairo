# Corrección del control y de la evaluación

La prueba diagnóstica de semilla 3031, episodio 1, llegó a la meta según
la pose real de Gazebo. Resultado y telemetría corregidos en
`telemetria_20261108_003318/`.

## Cambios

- El emulador publica los cinco sectores al recibir cada scan (5 Hz).
- El estado se publica una sola vez por sello de scan. Un sondeo de
  10 ms permite esperar odometría y sectores sin añadir otro periodo de
  200 ms ni repetir ruido sobre la misma observación.
- El agente decide al recibir el estado nuevo. Su temporizador solo
  detiene el movimiento si dejan de llegar estados frescos.
- La fricción de las ruedas pasa de 100000 a 1 en el modelo WSL.
  Es un ajuste de simulación, no una calibración física de un robot real.
- Se corrigió la copia del paquete: el workspace Ubuntu tiene su
  `setup.py` directamente en `~/kairo_ws/src`, no en un subdirectorio.
  El script ahora verifica el código instalado antes de iniciar la prueba.
- El monitor usa pose real para meta y longitud de trayectoria. Conserva
  la detección de colisión por LiDAR completo. La pose real no se entrega
  como observación al controlador. El monitor tolera la llegada asíncrona
  de la pose mientras haya muestras válidas recientes.

## Comparación diagnóstica

| Medida | Primera prueba | Prueba corregida |
|---|---:|---:|
| Antigüedad media de observación | 588,5 ms | 14,56 ms |
| Antigüedad máxima | 800 ms | 44 ms |
| Error medio posición odométrica respecto a pose real | 26,12 cm (49 pares) | 9,19 cm (45 pares) |
| Error máximo posición odométrica | 90,81 cm | 14,84 cm |
| Decisiones emparejadas con estado exacto | 52/52 | 54/54 |

En la prueba corregida: meta a 0,13245 m, 10,8 s simulados, trayectoria
real 1,38443 m y cero pasos de monitor sin registro. El análisis LiDAR a
pose real tuvo 49 pares y error absoluto medio 6,67 mm.

Son ejecuciones del mismo escenario con los mismos pesos y parámetros de
ruido. El flujo de eventos cambia la secuencia de ruido y el instante de
las acciones. No se puede atribuir toda la mejora a un solo cambio.

## Verificación y límites

Las pruebas de regresión cubren que una odometría situada en la meta no
produzca éxito si la pose real sigue lejos, que no se evalúe sin pose real
y que una llegada asíncrona breve no interrumpa un episodio.

Se conserva un intento intermedio inválido (`telemetria_20261108_003132`)
debido a la condición asíncrona corregida. No se cuenta como resultado de
la política. Las ejecuciones anteriores con código instalado antiguo se
conservan para trazabilidad, no como validación de la sincronización.

El error odométrico residual sigue siendo significativo. La transformación
inicial coincide con la pose real, pero el error aumenta al moverse; no se
ha demostrado una única causa física. Falta contrastar movimientos rectos
y giros de ambos signos para separar deriva del modelo y errores de marco.
No se han reentrenado ni cambiado pesos.

**El 50 % anterior es una medida histórica del monitor odométrico, no una
tasa física validada.** La primera prueba también había declarado una
falsa meta. Los informes originales llevan una corrección visible. Debe
repetirse el lote formal con el monitor basado en pose real una vez
resuelta o caracterizada la odometría.

## Repetir

```bash
bash /mnt/c/ProyectoKairo/scripts/diagnostico_transferencia_wsl.sh
```

Genera un directorio nuevo y verifica la instalación, las pruebas ROS,
el episodio, la parada y el emparejamiento completo de decisiones.
