# Comparación de política original y candidata

20 episodios nuevos por política, semilla 4080, epsilon cero y pesos congelados.
Agente ROS en ejecución continua; meta y trayectoria medidas con pose real.

| Política | Metas | Colisiones | Tiempos agotados | Éxito | Cumple 70 % |
|---|---:|---:|---:|---:|---|
| original | 6 | 11 | 3 | 30.0 % | No |
| candidata | 1 | 15 | 4 | 5.0 % | No |

Diferencia candidata − original: -25.0 puntos porcentuales.

Metas de ambas: 1; solo original: 5; solo candidata: 0; ninguna: 14.

Se verificaron pesos, muestra completa, geometría nominal idéntica y
uso de pose real en cada resultado. Colisión por LiDAR completo <0,13 m;
meta <0,15 m; máximo 300 pasos de 0,2 s. Las trayectorias y muestras de
cada ejecución se conservan en los subdirectorios de cada política.

La candidata recibió solo cinco episodios de ajuste fino con semilla
4060. Estos escenarios 4080 no se usaron para entrenarla ni reajustarla.
Cada resultado válido se contó una vez. Los errores de infraestructura
se conservan aparte y no se cuentan como fallos de la política.

Incidencias registradas: original 0, candidata 0.

Una ejecución por escenario y política, en dos lotes sucesivos: primero
original y después candidata. La geometría es la misma; la física y el
ruido pueden variar. Esta muestra no demuestra por sí sola superioridad
general ni elimina la incertidumbre estadística.

La política publicada no se reemplazó automáticamente. Los resultados
históricos calculados con el monitor odométrico anterior no son la
referencia de esta comparación. Las evaluaciones Gym auxiliares sirven
al registro del lote; la tabla compara únicamente Gazebo continuo.

## Correspondencia por escenario

| Episodio | Original | Candidata |
|---:|---|---|
| 1 | colision | tiempo_agotado |
| 2 | colision | colision |
| 3 | meta | tiempo_agotado |
| 4 | colision | colision |
| 5 | colision | colision |
| 6 | tiempo_agotado | colision |
| 7 | colision | colision |
| 8 | meta | colision |
| 9 | colision | tiempo_agotado |
| 10 | meta | colision |
| 11 | colision | colision |
| 12 | colision | colision |
| 13 | colision | colision |
| 14 | colision | colision |
| 15 | tiempo_agotado | colision |
| 16 | colision | colision |
| 17 | meta | meta |
| 18 | meta | colision |
| 19 | meta | tiempo_agotado |
| 20 | tiempo_agotado | colision |
