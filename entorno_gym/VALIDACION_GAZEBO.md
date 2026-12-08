# Ajuste fino con validación periódica y selección de checkpoint

Esta fase parte de la política original del entorno rápido. La candidata
del piloto anterior no se usa como inicialización, porque obtuvo 1/20
metas frente a 6/20 de la original en la prueba continua de semilla 4080.
Ambas ejecuciones y sus archivos permanecen intactos.

## Protocolo

- Diez episodios nuevos de entrenamiento, semilla 4100.
- Validación con tres escenarios fijos de semilla 4070, antes de entrenar
  (checkpoint 0) y después de los episodios 5 y 10.
- Semilla 4090 reservada para prueba futura; 4080 no se usa para seleccionar.
- Misma red 7→64→64→5, acciones, observaciones, recompensas y física.
- Adam nuevo con learning rate 0,00005; replay nuevo de 20000; batch 64;
  gamma 0,99, Huber y objetivo actualizado cada 500 pasos de entrenamiento.
- Epsilon inicial 0,2, decaimiento 0,995 y mínimo 0,05 en entrenamiento.
  En validación: epsilon cero.

La validación usa una copia NPZ congelada. No actualiza pesos ni añade
transiciones al replay, y no consume el RNG de exploración del agente.
Se comprueban esos invariantes después de cada validación completa.
Los tres escenarios se reutilizan intencionalmente para selección;
no constituyen una prueba independiente ni demuestran el 70 % del proyecto.

## Selección

Gana el checkpoint con mayor número de metas en los tres escenarios.
Los empates conservan el checkpoint anterior, incluida la referencia 0.
La recompensa media no rompe empates. Si ningún entrenamiento supera la
referencia, la selección conserva los pesos iniciales.

- `checkpoint_actual.pt` / `politica_actual.npz`: último aprendizaje.
- `checkpoint_mejor.pt` / `politica_mejor.npz`: checkpoint seleccionado.
- `seleccion.json`: episodio, metas, hash y regla de selección.
- `validacion_NNNN/`: copia congelada, tres resultados, CSV y checkpoint.
- `historial.csv` / `validaciones.csv`: registros separados por finalidad.
- `estado.json`: fase y avance del entrenamiento o de la validación.

El checkpoint 0 tiene pesos iguales a los de la original, aunque el NPZ
incluya metadatos de esta fase. Un hash de archivo distinto por metadatos
no significa que sus matrices de pesos hayan cambiado.

## Ejecución y reanudación

```bash
bash /mnt/c/ProyectoKairo/scripts/entrenar_validado_gazebo_wsl.sh
```

Genera una salida nueva, conserva copias de política, mundo y modelo,
verifica selección/aislamiento con pruebas sintéticas y ejecuta Gazebo
en una sesión exclusiva. No publica los nuevos pesos sobre la original.

```bash
bash /mnt/c/ProyectoKairo/scripts/entrenar_validado_gazebo_wsl.sh \
  RUTA_DE_EJECUCION TOTAL_OBJETIVO
```

El total es acumulado, no adicional. Se reanuda desde `checkpoint_actual`,
que conserva redes, Adam, replay, RNG, historial y validaciones confirmadas.
No se reanuda automáticamente desde `checkpoint_mejor`, que puede ser más
antiguo o corresponder a la referencia inicial sin replay aprendido.

Si se interrumpe una validación, sus resultados válidos se conservan por
escenario y no se repiten. Se comprueban semilla y hash de pesos antes de
reutilizarlos. Un episodio parcial de entrenamiento se conserva aparte,
pero sus transiciones no confirmadas se descartan al restaurar. La física
se reinicia: no se promete reproducir exactamente una trayectoria previa.

La selección se reconstruye desde el checkpoint confirmado y los archivos
de validación inmutables. El directorio tiene bloqueo de escritor y se
rechazan cambios de configuración, modelo o mundo al reanudar.

## Comprobaciones y límites

Las pruebas cubren desempate, mejora por metas, rechazo de duplicados,
validación sin aprendizaje ni consumo de RNG, conservación de resultados
válidos y rechazo de una copia de pesos diferente al reanudar validación.
Al terminar se verifica restauración del último checkpoint y coherencia
entre el checkpoint seleccionado y el NPZ seleccionado.

El entorno usa física pausada con acciones de 0,2 s. La selección final
todavía requiere una evaluación independiente de veinte episodios con
el agente ROS en ejecución continua y monitor de pose real. El tamaño
pequeño de validación puede producir selección por variabilidad; no se
debe presentar su porcentaje como la tasa formal de éxito del proyecto.
