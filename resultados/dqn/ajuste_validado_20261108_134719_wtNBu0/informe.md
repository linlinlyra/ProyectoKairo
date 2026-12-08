# Ajuste fino con validación periódica

Se completaron 10 episodios nuevos de entrenamiento (semilla 4100), 1125 transiciones y 1062 actualizaciones.
Se partió de la política original, con replay/Adam nuevos, learning rate
0,00005 y epsilon inicial 0,2 con decaimiento 0,995 y mínimo 0,05.

## Selección por validación

| Checkpoint de entrenamiento | Metas / 3 | Colisiones | Tiempos agotados | Retorno medio |
|---:|---:|---:|---:|---:|
| 0 | 2/3 | 0 | 1 | 77.971 |
| 5 | 1/3 | 1 | 1 | -9.272 |
| 10 | 2/3 | 0 | 1 | 77.843 |

**Checkpoint seleccionado: 0, con 2/3 metas en validación.**

La selección solo cambia si aumenta el número de metas; los empates
conservan el checkpoint anterior. El checkpoint 0 representa la política
original antes de aprender. La recompensa media no rompe empates.

Los tres escenarios de semilla 4070 son validación reutilizada para
seleccionar, no una prueba independiente. Epsilon cero y sin añadir
transiciones al replay, actualizar pesos ni consumir RNG de exploración.
Se conservaron resultados válidos al reanudar. La prueba formal de veinte
episodios queda pendiente en escenarios nuevos (4090 reservado); no se
reutiliza 4080 para seleccionar pesos y llamarlo prueba nueva.

## Entrenamiento

| Episodio | Resultado | Pasos | Retorno |
|---:|---|---:|---:|
| 1 | meta | 35 | 113.099 |
| 2 | tiempo_agotado | 300 | -2.731 |
| 3 | colision | 165 | -161.132 |
| 4 | colision | 51 | -139.690 |
| 5 | colision | 43 | -146.315 |
| 6 | colision | 118 | -163.869 |
| 7 | colision | 52 | -152.099 |
| 8 | tiempo_agotado | 300 | -11.684 |
| 9 | colision | 26 | -141.288 |
| 10 | meta | 35 | 116.939 |

## Archivos e integridad

`checkpoint_actual.pt` y `politica_actual.npz` conservan el último estado
de aprendizaje. `checkpoint_mejor.pt` y `politica_mejor.npz` corresponden
a la selección validada, aunque gane la inicial. `seleccion.json` guarda
la regla y el episodio. Las validaciones congeladas y sus CSV están en
`validacion_NNNN/`; la auditoría verificó UUID, hashes, metas y coherencia
entre política y checkpoint seleccionado. La restauración del último
checkpoint se verificó con redes, Adam, replay, contadores y RNG.

No se reemplazó la política publicada. El resultado sobre tres escenarios
no demuestra el 70 % requerido en veinte episodios de Gazebo continuo.
