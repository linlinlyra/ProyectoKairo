# Ajuste fino con validación periódica

Se completaron 20 episodios acumulados de entrenamiento (semilla 4100), 1493 transiciones y 1430 actualizaciones.
Se partió de la política original, con replay/Adam nuevos, learning rate
0,00005 y epsilon inicial 0,2 con decaimiento 0,995 y mínimo 0,05.

## Selección por validación

| Checkpoint de entrenamiento | Metas / 3 | Colisiones | Tiempos agotados | Retorno medio |
|---:|---:|---:|---:|---:|
| 0 | 2/3 | 0 | 1 | 77.971 |
| 5 | 1/3 | 1 | 1 | -9.272 |
| 10 | 2/3 | 0 | 1 | 77.843 |
| 15 | 0/3 | 2 | 1 | -94.179 |
| 20 | 1/3 | 2 | 0 | -55.655 |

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
| 11 | colision | 50 | -145.504 |
| 12 | colision | 21 | -141.140 |
| 13 | meta | 23 | 108.703 |
| 14 | meta | 34 | 108.664 |
| 15 | colision | 54 | -133.660 |
| 16 | colision | 10 | -150.787 |
| 17 | colision | 39 | -148.219 |
| 18 | colision | 51 | -147.364 |
| 19 | meta | 38 | 116.759 |
| 20 | colision | 48 | -141.891 |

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

## Procedencia de la continuación

Se heredaron 10 episodios confirmados y se ejecutaron 10 adicionales en este directorio.
Origen: `C:\ProyectoKairo\resultados\dqn\ajuste_validado_20261108_134719_wtNBu0`.
Se restauraron redes, optimizador, replay y RNG desde el último checkpoint,
sin reiniciar el aprendizaje. Las validaciones heredadas se conservaron;
las nuevas corresponden a los hitos posteriores. El experimento de origen permanece intacto.
