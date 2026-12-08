# A* y Pure Pursuit implementados con MATLAB y ROS 2

Piloto válido: `piloto_4070_20261108_v2`. Se usaron los componentes reales
`plannerAStarGrid` y `controllerPurePursuit` de MATLAB R2023a, conectados al
nodo ROS `agente_astar` en WSL mediante solicitudes y respuestas JSON por UUID.

Seis ejecuciones de desarrollo, tres por modo, con la misma semilla 4070,
los mismos escenarios físicos y odometría de ruedas con el ruido del
estado existente. El planificador dispone de mapa; el DQN no se modificó.

| Modo de mapa | Metas | Colisiones | Tiempo agotado | Casos sin ruta |
|---|---:|---:|---:|---:|
| Perfecto | 0/3 | 1 | 2 | 0 |
| Desactualizado | 0/3 | 1 | 2 | 2 |

Los tres mapas perfectos produjeron rutas. En los mapas desactualizados,
el episodio k usa los obstáculos de k−1; el episodio 0 solo aporta mapa.
Dos mapas no tenían ruta y se mantuvo orden cero, sin borrar obstáculos
ni retirar esos casos. Sus resultados fueron tiempos agotados a 60 s.

## Hallazgo de seguimiento y localización

En los dos tiempos agotados del mapa perfecto, la pose observada por el
seguidor quedó cerca de la meta y ordenó parar, aunque la pose real
permanecía lejos:

| Episodio | Distancia a meta observada (m) | Distancia a meta real al terminar (m) | Separación entre poses al último control (m) |
|---:|---:|---:|---:|
| 1 | 0,089 | 0,596 | 0,520 |
| 2 | 0,099 | 1,057 | 1,016 |

En estos dos emparejamientos, los timestamps de la pose observada y la
pose real diferían 3 ms. La separación incluye el ruido añadido a la
localización, pero su magnitud supera ampliamente los milímetros de
ruido configurados. La ejecución 3 con mapa perfecto terminó por el
criterio de colisión LiDAR y tenía unos 0,307 m de separación entre poses
en el último control, emparejado con 47 ms de diferencia.

El gráfico `rutas_y_trayectorias.png` distingue ruta planificada,
localización usada y trayectoria real. La planificación encontró rutas
geométricamente libres en el mapa perfecto; eso no garantiza que la pose
estimada permita seguirlas ni aísla todos los efectos dinámicos del robot.
No se atribuyen todos los fallos a una sola causa sin otra comparación.

## Verificación

- Veintitrés pruebas ROS aprobadas, incluidas respuestas de otro episodio,
  límites de movimiento y valores no finitos.
- Seis UUID distintos y geometría física nominal igual entre modos.
- Rutas verificadas por muestreo de segmentos contra los obstáculos del
  mapa usado; extremos coincidentes con inicio/meta y radio de seguridad.
- Hashes intactos de física, política DQN y fuentes principales; copias en
  `fuentes/`. Código complementario conservado al cierre con sus hashes.
- Servidor MATLAB cerrado normalmente después de 1279 solicitudes;
  ningún archivo de incidencia ni error de servidor en el piloto válido.
- Gráfico inspeccionado y CSV con tiempos de planificación, cálculo y
  transporte separados. Pure Pursuit promedió 0,93–1,60 ms por ciclo en
  los episodios con mapa perfecto; eso no incluye transporte de archivos.

La primera captura `piloto_4070_20261108` se interrumpió por un error de
acceso a un archivo compartido. Se preservó como infraestructura, no se
mezcló con estos resultados y se corrigió usando archivos inmutables por
solicitud, reintento de lecturas transitorias y calentamiento de MATLAB.

## Alcance y siguiente comprobación

La implementación está conectada y probada, pero el seguimiento todavía
no demuestra un desempeño satisfactorio. Es un piloto sobre tres escenarios
ya observados, no las diez pruebas por modo del avance ni las veinte por
método de la entrega final. La semilla 4090 continúa reservada.

El siguiente experimento útil es repetir el seguimiento A* con localización
idealizada, en una salida separada y con los mismos parámetros. Eso permite
comprobar qué fallos persisten al quitar la deriva de ruedas, antes de
elegir una solución de localización o modificar otra vez el DQN. No se ha
cambiado automáticamente la fuente de pose predeterminada.

Guía y comandos: `matlab/README_ASTAR.md`. Informe, CSV, rutas, controles,
resultados por episodio y auditoría: `piloto_4070_20261108_v2/`.
