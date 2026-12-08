# Ensayo aislado del contacto del apoyo trasero

**Decisión: cambio descartado y modelo anterior restaurado.**

Se probó únicamente añadir fricción tangencial cero (`mu=mu2=0`) al
contacto esférico de `caster_back_link`. Se mantuvieron las ruedas,
inercias, geometría, acciones y control. El DQN permaneció desactivado.

La referencia fue `movimientos_20261108_010025`; la prueba candidata,
`movimientos_20261108_083700`. Cada una incluye un giro cerrado en cada
sentido, a 0,05 m/s y ±1,2 rad/s durante 3 s simulados, con reset.

| Medida | Izquierda antes | Izquierda candidata | Derecha antes | Derecha candidata |
|---|---:|---:|---:|---:|
| Error angular absoluto final (rad) | 1,0601 | 0,9677 | 0,8370 | 0,8736 |
| Error posición final (m) | 0,0169 | 0,0229 | 0,1144 | 0,1185 |
| Pendiente angular real desde 0,5 s (rad/s) | +0,9605 | +1,0544 | −1,0773 | −1,0655 |

En el último par guardado, el error angular mejoró aproximadamente 8,7 %
a izquierda y empeoró 4,4 % a derecha. No cumple el criterio registrado en `protocolo.json`:
reducir al menos 20 % el error angular en ambos sentidos y no aumentar
el error de posición en más de 5 cm. Por eso no se conserva.

El log contiene dos pares consecutivos de ensayos. En el primer par, los
errores angulares fueron 0,7494 y 1,1182 rad (izquierda y derecha): tampoco
cumple el criterio en ambos sentidos. Los CSV y el resumen JSON del
directorio conservan el último par; las métricas de los cuatro ensayos
se han extraído del log a `todos_los_ensayos_del_log.json`. No se dispone
del CSV del primer par porque se reutilizaron los nombres de archivo.
Se añadió una protección para rechazar directorios con un resumen previo.

La simulación presenta variabilidad; esto no
demuestra que el apoyo sea irrelevante, sino que el cambio probado no
tiene evidencia suficiente para adoptarse. Se conservan las métricas
de los dos pares y no se selecciona el par más favorable.

También se contrastó la inercia de la base con el modelo Burger del
repositorio descargado: ambos contienen 1,9527e−02 en sus tres términos
diagonales. No se encontró una diferencia accidental que justificara
corregir esos valores; no se modificaron.

## Evidencia e integridad

- `modelo_antes.sdf`: respaldo del modelo anterior.
- `modelo_candidato.sdf`: modificación evaluada.
- `comparacion.json` y `comparacion.csv`: comparación numérica.
- `ejecucion.log`: ejecución del candidato.
- El directorio candidato conserva manifiestos, CSV de muestras y resumen.
- La restauración se verificó por SHA-256 contra `modelo_antes.sdf`.
- No se cambiaron pesos ni se obtuvo una nueva tasa de éxito del DQN.

## Siguiente trabajo

Caracterizar con repeticiones la respuesta angular transitoria y su
variabilidad antes de adoptar otro ajuste físico. Los datos actuales
justifican modelar el retraso de giro en el entorno de entrenamiento,
pero no un factor angular constante ni una nueva inercia arbitraria.
Después se debe validar una política nueva con el monitor de pose real.
