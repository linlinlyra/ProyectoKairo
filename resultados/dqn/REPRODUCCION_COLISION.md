# La colisión anterior no se reprodujo en tres repeticiones

Directorio: `reproduccion_colision_20261108_152334_kL5pIj`.
Se repitió el escenario 4070/3, con la política original congelada,
localización idealizada, los mismos ruidos y el mismo modelo físico.
Se verificó que robot, meta y obstáculos nominales coinciden con la
ejecución que había terminado en colisión.

| Repetición | Resultado | Tiempo simulado |
|---:|---|---:|
| 1 | Meta | 9,605 s |
| 2 | Meta | 10,009 s |
| 3 | Meta | 9,607 s |

Las tres ejecuciones son válidas y tienen UUID diferentes. Estos éxitos
no reemplazan la colisión anterior ni se suman a una tasa formal: son
repeticiones diagnósticas del mismo escenario ya observado. La ejecución
anterior terminó por el umbral LiDAR de 0,13 m al centro, no por un sensor
de contacto.

## Qué sí se observó

En cada repetición se encontraron diez intervalos con giro real opuesto
a la orden, de 48, 50 y 48 intervalos medidos respectivamente. Se usa la
velocidad media durante hasta 0,2 s después de cada orden, con umbrales
de magnitud para evitar contar fluctuaciones próximas a cero.

En la primera repetición, a los 2,58 s la orden cambió de +0,5 a −0,5 rad/s.
El giro real medio del siguiente intervalo seguía siendo +0,665 rad/s;
en los intervalos siguientes fue +0,406 y +0,183 rad/s. La respuesta
gradual confirma una discrepancia entre orden y movimiento instantáneo.
No permite atribuir por sí sola la colisión anterior a inercia, contacto,
temporización o una causa específica. Las acciones no incluían parada:
todas ordenan avance de 0,05 o 0,15 m/s. La desactivación final del monitor
no cuenta como frenado elegido por la política.

La colisión anterior no tenía una traza de órdenes equivalente; por tanto
no podemos identificar ahora la acción exacta que la provocó ni comparar
su secuencia completa con estas tres. Las nuevas trazas quedan guardadas
para los próximos experimentos.

## Decisión

No cambiar pesos ni parámetros físicos basándose en este caso. La muestra
muestra variación entre ejecuciones, no una colisión repetible. Conviene
verificar la repetibilidad del reinicio y los transitorios de movimiento
antes de atribuir el fallo a la política y lanzar otro ajuste largo.
El origen exacto de la variación sigue sin estar aislado.

Se verificaron hashes de política, modelo y mundo; permanecen iguales.
Las tres pruebas numéricas del estimador de velocidades pasaron, incluida
orientación que cruza ±π y rechazo de extrapolaciones. El gráfico
`diagnostico_colision.png` se inspeccionó visualmente. Los CSV de respuesta,
JSONL de sensores/órdenes, resultados del monitor y comprobaciones finales
están en el directorio del experimento. No se usó la semilla reservada 4090.
