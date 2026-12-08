# Continuación del DQN hasta veinte episodios acumulados

Directorio: `continuacion_validada_20_20261108`.
Se conservaron los diez episodios previos y se ejecutaron diez más,
restaurando redes, Adam, replay y RNG. Se mantuvieron la física, las siete
observaciones, las cinco acciones, el ruido y los hiperparámetros.

Los diez episodios adicionales aportaron 368 transiciones y 368
actualizaciones, con tres metas y siete colisiones durante exploración.
El total acumulado es veinte episodios, 1493 transiciones y 1430
actualizaciones. Esto no equivale a veinte pruebas independientes de éxito.

| Checkpoint | Metas de validación | Colisiones | Tiempo agotado |
|---:|---:|---:|---:|
| 0, referencia | 2/3 | 0 | 1 |
| 5, heredado | 1/3 | 1 | 1 |
| 10, heredado | 2/3 | 0 | 1 |
| 15, nuevo | 0/3 | 2 | 1 |
| 20, nuevo | 1/3 | 2 | 0 |

Se conserva el checkpoint 0. Las matrices de la política seleccionada son
exactamente iguales a las de la original. No se reemplazaron los pesos
publicados ni se mejoró la selección mediante esta continuación.

## Integridad comprobada

La auditoría confirmó que los diez episodios heredados coinciden fila por
fila con el origen, que los resultados y pesos de sus tres validaciones
se conservaron byte por byte y que el checkpoint original no cambió.
Los episodios adicionales son exactamente 11–20; sus pasos coinciden con
el incremento de los contadores. Modelo, mundo y política publicada
conservan sus hashes.

La selección tiene veinte UUID de entrenamiento y quince de validación,
sin duplicados ni UUID compartidos entre ambos conjuntos. Estos quince
UUID corresponden a cinco evaluaciones de los mismos tres escenarios
4070, no a quince escenarios independientes. Las nueve validaciones
heredadas no se ejecutaron otra vez. Se verificó la restauración del último
checkpoint y una reanudación completada sin nuevos episodios. Las dos
pruebas de selección y aislamiento pasaron.

Evidencia: `auditoria_continuacion.json`, `auditoria_seleccion.json`,
`verificacion_checkpoint.json`, `historial.csv`, `validaciones.csv` y el
informe detallado del directorio. El último estado de aprendizaje sigue
disponible en `checkpoint_actual.pt`, separado del mejor seleccionado.

## Decisión y alcance

No prolongar automáticamente este mismo ajuste basándose en sus resultados
de entrenamiento: las validaciones 15 y 20 quedaron por debajo de la
referencia. Este resultado se limita a la continuación ensayada y a tres
escenarios de selección; no demuestra que un DQN no pueda aprender el
problema ni mide su tasa general de éxito.

La prueba formal de veinte escenarios nuevos sigue pendiente y la semilla
4090 continúa reservada. La última comparación formal de la política
original en 4080 fue 6/20; no se sustituye por los porcentajes de esta
validación. Todavía no se ha demostrado el 70 % requerido.

El siguiente avance útil del proyecto es preparar una referencia A* en el
mismo entorno, que permita comparar planificación y seguimiento con el
DQN antes de otro cambio de aprendizaje. Eso también avanza la comparación
de métodos pendiente; no se ha implementado en esta continuación.
