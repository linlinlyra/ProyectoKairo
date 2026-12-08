# Diagnóstico de localización en Gazebo

Política original congelada; tres escenarios de validación (4070) por fuente.
Ejecución ROS continua, sin aprendizaje. Se conserva la odometría de ruedas en /odom.
En mundo_idealizado solo la localización del estado usa pose del mundo, con el mismo ruido añadido una vez.

| Episodio | Ruedas | Mundo idealizado |
|---:|---|---|
| 1 | tiempo_agotado | meta |
| 2 | meta | meta |
| 3 | meta | colision |

| Fuente para el estado | Metas | Deriva ruedas máxima (m) | Edad media estado (s) |
|---|---:|---:|---:|
| ruedas | 2/3 | 0.413 | 0.0116 |
| mundo_idealizado | 2/3 | 0.856 | 0.0123 |

La deriva se mide entre ruedas alineadas al inicio y pose real, emparejadas a menos de 60 ms.
Sus máximos proceden de trayectorias diferentes; no son una comparación de precisión de dos sensores.
El monitor de metas y trayectorias usa pose real en ambos lotes; la colisión usa LiDAR completo.
Se verificaron seis UUID distintos, escenarios nominales iguales, fuentes activas y hashes de código, física y pesos.
Los lotes son sucesivos y tienen una ejecución por escenario; física y entrega de mensajes pueden variar.
Una diferencia de resultado es evidencia diagnóstica, no una estimación causal concluyente ni una mejora del robot real.
Esta muestra reutiliza validación y no demuestra el 70 % en veinte pruebas independientes.
No se cambió la configuración predeterminada, no se publicaron otros pesos y no se usó la semilla reservada 4090.
