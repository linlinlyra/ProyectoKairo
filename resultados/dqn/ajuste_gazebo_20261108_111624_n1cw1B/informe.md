# Piloto de ajuste fino del DQN en Gazebo

Se completaron 5 episodios con semilla 4060: 756 transiciones y 693 actualizaciones Adam.

| Episodio | Resultado | Pasos | Retorno | Pérdida media |
|---:|---|---:|---:|---:|
| 1 | colision | 64 | -133.778 | 3.3643 |
| 2 | colision | 56 | -149.700 | 2.5137 |
| 3 | colision | 294 | -172.233 | 1.6979 |
| 4 | tiempo_agotado | 300 | -1.162 | 1.4643 |
| 5 | meta | 42 | 116.930 | 1.1594 |

Son resultados de entrenamiento con epsilon cercano a 0,1, no una
evaluación independiente ni una tasa de éxito para el requisito del
proyecto. La pérdida no demuestra mejora de navegación.

## Integridad y recuperación

Se verificaron retornos contra CSV, scans nuevos por paso y flags de
terminación. Los timeouts completos tienen 300 pasos (60 s simulados).
La edad máxima de scan en el piloto fue 0.179 s.

El checkpoint recupera exactamente red online, red objetivo, Adam,
replay, contadores y RNG de exploración/replay. Dos restauraciones
producen el mismo siguiente minibatch. Las comprobaciones se guardan
en `verificacion_checkpoint.json` y `auditoria_piloto.json`.

Los nuevos pesos están en `politica_actual.npz`; no se publicaron sobre
`modelos/dqn/politica.npz` ni fueron seleccionados por validación.
El optimizador y replay empezaron nuevos; la red partió de la política
Gym seleccionada del episodio 1000. Learning rate 0,0001; gamma 0,99;
minibatch 64; objetivo cada 500 pasos; epsilon 0,1 con decaimiento 0,995.

## Incidencias

Antes de la ejecución completa hubo dos intentos interrumpidos por
falta de una observación alineada, en step y en reset. No se contaron
como episodios ni como colisiones. Sus registros se conservan. Se
ampliaron las colas del entorno de entrenamiento para conservar las
ráfagas de mensajes generadas por el avance de física. Se reanudó desde
el checkpoint confirmado, descartando transiciones del episodio parcial.

## Siguiente comprobación

Comparar la candidata y la política original con epsilon cero, pesos
congelados y escenarios separados del entrenamiento. La evaluación
formal debe incluir el agente ROS en ejecución continua y monitor de
pose real; los resultados del entrenamiento pausado no la sustituyen.
