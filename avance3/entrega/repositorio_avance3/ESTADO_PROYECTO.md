# Estado del proyecto Kairo

## Avance 3

La [guía del Avance 3](avance3/README.md) reúne A*, control difuso y DQN.
La evaluación completó 100 episodios válidos en Gazebo, 20 por variante,
con semilla 4090 y pose de mundo idealizada con ruido. La
[tabla comparativa](resultados/avance3/comparacion.csv) registra 1/20 metas
para A* perfecto, 2/20 para A* desactualizado, 12/20 para difuso continuo,
8/20 para difuso discreto y 15/20 para DQN.

La evaluación independiente del DQN alcanzó 15/20 metas en Gazebo
(75 %) y 13/20 en Gymnasium (65 %) sobre los mismos escenarios. La
validación del checkpoint guardado, con semilla 2026 en Gymnasium, dio
18/20. El historial del entrenamiento base contiene 1500 episodios.
En esa misma validación, el DQN original de `dqn_run1.zip` alcanzó 13/20
después de adaptar el formato de sus matrices.

MATLAB generó rutas en los 20 mapas perfectos. El seguidor registró 19
colisiones en ese modo. Con mapas desactualizados, ocho episodios
quedaron sin ruta y agotaron el tiempo simulado sin colisionar.

## Antecedentes del Avance 1 y Avance 2

Actualización del 10/11/2026: el Avance 1 del documento original se completó
en la copia `ProyectoKairo_AVANCE1/`: integración ROS 2/WSL, comparación
Gym/Gazebo de 15 rangos (máximo 6,33 mm) y 10 episodios A* por modo, semilla
4310. Resultado: 3/10 metas con mapa perfecto y 1/10 con mapa k−1.
La localización de ese lote es simulada idealizada con ruido, declarada;
no sustituye una prueba de odometría de ruedas ni la comparación final.
El reporte actualizado conserva las nueve páginas originales y los extras.

El Avance 2 tiene controlador difuso Mamdani, réplica Python y 48 ejecuciones
antes/después auditadas; se prepararon informe y demostración. Se conservan los
avances previos de A* y del DQN; la entrega final del proyecto sigue separada.

| Parte del proyecto | Estado comprobado | Lo que queda |
|---|---|---|
| Ubuntu WSL2, ROS 2 y Gazebo | Funcionan; tópicos y servicios integrados | Mantener el entorno reproducible |
| Arena, episodios y sensores | Seis cilindros, reinicios por semilla, cinco sectores y estado de siete valores implementados | Conservar las mismas condiciones en la comparación |
| Entorno rápido Gymnasium | Implementado y usado para entrenar | Documentación final de equivalencia y limitaciones |
| Punto 1.4: A* en MATLAB | Avance 1 original: diez episodios por modo completados y auditados en la copia, semilla 4310 | Mejorar el seguimiento para la entrega final; no interpretar completar las muestras como éxito garantizado |
| Control difuso / Avance 2 | MATLAB/FIS y Python; paridad de diez entradas, cobertura de 45 reglas y supervisor verificados; 48 casos auditados; reporte de dos páginas y demostración preparados | Presentar los archivos; el navegador de verificación bloqueó la apertura del HTML local |
| DQN | Entrenado 1500 episodios en el entorno rápido; ajuste validado de 20 episodios acumulados en Gazebo | Mejorar/validar transferencia y demostrar el 70 % requerido |
| Evaluación final de cinco casos | Pendiente | Veinte episodios por caso con la misma semilla y controladores congelados |
| Informe IEEE, vídeo y entrega final | Pendientes | Integrar resultados, discusión, vídeo y repositorio de entrega |

## Resultados que no deben confundirse

- Avance 2: V1 alcanzó 15/24 metas y V2, 14/24. En los veinte aleatorios
  ambas lograron 13/20. El rediseño no mejoró el total; V1 permanece como
  referencia. Se usó localización idealizada con ruido y la misma validación
  de un retorno LiDAR aislado en ambos lotes. No se compara directamente
  con los pilotos previos que usaban ruedas y el scan sin esa validación.

- El entrenamiento inicial DQN contiene 1500 episodios; los pesos elegidos
  corresponden al checkpoint 1000, seleccionado por validación.
- La última comparación de veinte episodios continuos en Gazebo con el
  monitor corregido dio 6/20 metas a la política original, semilla 4080.
  Todavía no demuestra el umbral de 14/20 metas.
- El ajuste fino posterior llegó a veinte episodios acumulados de
  entrenamiento. Su checkpoint 20 logró 1/3 metas de validación frente a
  2/3 de la referencia. Se conservaron los pesos originales.
- A* con ruedas obtuvo 0/3 metas tanto en mapa perfecto como en mapa
  desactualizado. En los mapas perfectos había rutas; la diferencia entre
  localización usada y pose real llegó a 1,016 m al último control.
- Los seis ensayos del reinicio pasaron sus comprobaciones diagnósticas.
  Eso no implica que la localización permanezca precisa al moverse.

La comparación de los tres mapas perfectos de A* terminó con 0/3 metas
usando ruedas y 2/3 con localización idealizada y el mismo ruido. Se
verificaron rutas, escenarios, física y código de control iguales. El
tercer escenario colisionó con ambas fuentes: queda un fallo de
seguimiento incluso al quitar la deriva acumulada de ruedas. El gráfico
muestra desviaciones y oscilaciones de trayectoria que conviene reducir.

El diagnóstico idealizado no cambia automáticamente la fuente de pose
predeterminada y no representa una solución para el robot físico. Su
informe está en `resultados/astar/idealizado_4070_20261108_v2/`.

El bloque difuso ya está implementado y el cierre actual corresponde al
Avance 2. Para la entrega final todavía hay que ajustar el seguimiento A*,
mejorar la transferencia DQN y fijar una configuración común para comparar
los cinco casos. Los lotes con localización y validación de scan distintas
no deben agregarse como si fueran una comparación homogénea.

## Protocolo definido al cierre del Avance 2

Las diez ejecuciones por modo del Avance 1 se completaron en la copia
`ProyectoKairo_AVANCE1/`, con la configuración allí declarada. La comparación final exige
veinte episodios para cada uno de cinco casos: A* perfecto, A*
desactualizado, difuso continuo, difuso discretizado y DQN sin exploración.
Los pilotos históricos de tres escenarios no completaban esas muestras. La semilla
4090 sigue reservada para una evaluación independiente, una vez fijados
los controladores y la configuración que se compararán.

La Unidad 4 y la transferencia al robot físico son trabajo posterior;
el estado de este archivo corresponde al proyecto en simulación.
