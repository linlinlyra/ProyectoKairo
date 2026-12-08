# Resultado del diagnóstico de localización

Experimento completado: `ablacion_localizacion_20261108_143115_k9b5pJ`.
La política original y la física se mantuvieron congeladas. Veinte pruebas
del paquete ROS pasaron, incluidas la selección de entidad/marco y la
ausencia de una segunda transformación para la localización idealizada.

| Escenario 4070 | Ruedas | Mundo idealizado |
|---:|---|---|
| 1 | Tiempo agotado (60 s) | Meta (6,4 s) |
| 2 | Meta (8,015 s) | Meta (9,609 s) |
| 3 | Meta (9,601 s) | Colisión (5,402 s) |

Ambas configuraciones alcanzaron dos de tres metas. El cambio de fuente
afecta al comportamiento, pero esta muestra no muestra una mejora global
de éxito. No justifica sustituir la localización actual ni atribuir todos
los fallos a la deriva. El caso 3 demuestra que el controlador aún puede
colisionar con localización idealizada. La dinámica, las observaciones y
la política siguen siendo posibles causas; no se aisló su contribución.

En el lote de ruedas, la separación máxima registrada entre ruedas
alineadas al inicio y pose real fue de 0,413 m. En el lote idealizado las
ruedas siguieron midiendo y llegaron a separarse 0,856 m; ese segundo valor
describe otra trayectoria, no el error de la localización idealizada.
Las muestras de deriva admiten hasta 60 ms de separación temporal.

Se verificaron seis UUID únicos, geometría nominal idéntica y monitor de
pose real en los dos lotes. No hubo incidencias de infraestructura durante
estos seis episodios. El arranque previo `ablacion_localizacion_20261108_143027_VHvdMG`
se detuvo antes de completar episodios porque el registrador publicaba en
`/cmd_vel`; se corrigió para hacerlo exclusivamente suscriptor. Sus logs
se conservaron y no se mezclaron con la comparación válida.

Decisión: conservar ruedas como fuente predeterminada y mantener la
política publicada. La opción `mundo_idealizado` queda disponible solo
como diagnóstico explícito. No equivale a una mejora del robot físico.
Antes de otro entrenamiento largo conviene reproducir el escenario 3 y
aislar el efecto de la respuesta de giros y frenado en la colisión, sin
cambiar simultáneamente sensores, acciones y política.

Los escenarios 4070 ya se habían usado para validar. Este diagnóstico no
es una prueba formal independiente ni demuestra el 70 % requerido; la
semilla 4090 continúa reservada. El informe detallado, los registros y
las comprobaciones están en el directorio del experimento; la guía está
en `entorno_gym/ABLACION_LOCALIZACION.md`.
