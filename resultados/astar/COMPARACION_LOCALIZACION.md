# A* mejoró de cero a dos metas al cambiar la localización

Comparación válida: `piloto_4070_20261108_v2` (ruedas) frente a
`idealizado_4070_20261108_v2` (localización idealizada), solo mapa perfecto.
Se conservaron rutas, geometría nominal, código de control y observación,
modelo físico, ruido y parámetros de Pure Pursuit. No se cambiaron los
pesos del DQN ni la fuente de pose predeterminada.

| Escenario 4070 | Ruedas | Idealizado |
|---:|---|---|
| 1 | Tiempo agotado: 60 s | Meta: 10,611 s |
| 2 | Tiempo agotado: 60 s | Meta: 21,401 s |
| 3 | Colisión: 9,603 s | Colisión: 5,007 s |

El resultado apoya que la diferencia de localización perjudica al
seguimiento en los dos primeros casos. En el tercero persiste una colisión
con localización idealizada: hay trabajo de seguimiento y dinámica que
no desaparece al quitar la deriva de ruedas. El gráfico muestra
oscilaciones y desvíos de la ruta incluso en las llegadas a meta.
Tres pares de ejecuciones no demuestran una causa única ni superioridad
general; los episodios y parámetros ya eran conocidos durante desarrollo.

La separación final entre la pose idealizada observada y la pose real
emparejada fue de aproximadamente 7,3, 11,5 y 4,3 mm, con desfases de 20,
70 y 20 ms. Son mediciones al último control, con ruido y trayectorias de
distinta duración; no deben interpretarse como una comparación calibrada
de precisión entre dos sensores del robot físico.

## Verificación

Las 23 pruebas ROS pasaron. La auditoría confirmó seis UUID distintos
entre las referencias de ruedas y las nuevas ejecuciones, rutas idénticas
punto por punto, escenarios nominales iguales, mismas fuentes de código,
física y ruido. El piloto válido cerró normalmente sus procesos y no
registró incidencias de MATLAB. La captura previa
`idealizado_4070_20261108` se interrumpió por un cierre interno de MATLAB
(`0xc0000374`, corrupción de heap) y se conservó como infraestructura;
no se mezcló con la comparación. La repetición no cambió parámetros ni
repitió fallos válidos de navegación para buscar una meta.

Evidencia en el directorio válido: `comparacion_localizacion.json`,
`comparacion_localizacion.md`, `comparacion_localizacion.png`, resultados
por UUID, CSV y trazas. El gráfico se revisó visualmente.

## Dónde estamos en el proyecto

Estamos validando el punto 1.4, A* en MATLAB. La infraestructura, episodios,
sensores y entorno rápido están implementados. El DQN ya fue entrenado
durante 1500 episodios en el entorno rápido y tuvo 20 episodios acumulados
de ajuste en Gazebo, pero todavía no demuestra el 70 % requerido.
Faltan el controlador difuso y la comparación final de cinco casos.
El estado completo está en `ESTADO_PROYECTO.md` en la raíz del proyecto.

Quedan las diez ejecuciones por modo A* del avance y las veinte por caso
de la evaluación final. Esta comparación diagnóstica no sustituye esas
muestras y no utilizó la semilla reservada 4090. El siguiente paso es
reducir el desvío de seguimiento A* y validar el cambio por separado.
