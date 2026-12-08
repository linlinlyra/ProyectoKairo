# Comparación de localización en A*

Tres escenarios ya observados de mapa perfecto (4070), una ejecución por fuente.
Se verificaron rutas idénticas, geometría nominal, código de control/observación, física y ruido iguales.
La fuente de pose es ruedas en la referencia y mundo idealizado en el diagnóstico.

| Episodio | Ruedas | Idealizado |
|---:|---|---|
| 1 | tiempo_agotado | meta |
| 2 | tiempo_agotado | meta |
| 3 | colision | colision |

Metas: ruedas 0/3; idealizado 2/3.

El diagnóstico idealizado usa pose real del mundo con el mismo ruido añadido una vez.
No representa encoders ni una solución demostrada para el robot real; no se cambió la fuente predeterminada.
Los resultados no se suman a una tasa formal ni sustituyen diez o veinte escenarios nuevos.
Las trayectorias pueden diferir; física y entrega de mensajes conservan variabilidad entre ejecuciones.
Esta comparación ayuda a separar localización y seguimiento, pero tres casos no prueban una causa única.
No se reajustó el seguidor entre casos ni se usó la semilla reservada 4090.
