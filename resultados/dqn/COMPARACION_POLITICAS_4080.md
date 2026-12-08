# Comparación independiente: original frente a candidata

Directorio de este lote:
`comparacion_politicas_4080_20261108_123136_J9goVe/`.

## Resultado completo

| Política | Metas | Colisiones | Tiempos agotados | Éxito |
|---|---:|---:|---:|---:|
| Original | 6 | 11 | 3 | 30 % |
| Candidata del piloto | 1 | 15 | 4 | 5 % |

La candidata obtuvo 25 puntos porcentuales menos en esta muestra.
Ambas alcanzaron meta en un escenario; solo la original, en cinco;
solo la candidata, en ninguno; ninguna, en catorce. Ninguna alcanza
el requisito de 14 metas de 20.

Se completaron 40 ejecuciones con UUID distintos, cero incidencias de
infraestructura, geometría nominal idéntica y pose real verificada en
cada resultado. Pasaron las siete pruebas de agregación/emparejamiento.
El modelo físico y la política publicada conservan sus hashes originales.

**No se adopta la candidata como reemplazo.** Se conserva para trazabilidad
en su subdirectorio y en el piloto. La original sigue como referencia,
pero su 30 % tampoco constituye una solución que cumpla el proyecto.
El detalle está en `informe.md`, `comparacion.json`, `comparacion.csv`,
`comparacion.png` y `decision.json` del directorio del lote.

El siguiente entrenamiento debe incluir validación periódica para guardar
el mejor checkpoint, con escenarios distintos del entrenamiento. Estos
resultados no justifican publicar los últimos pesos solo por terminar
el entrenamiento. La muestra 4080 ya se ha observado: no debe usarse
para seleccionar el siguiente checkpoint y presentarse después como una
prueba independiente nueva.

## Protocolo

- Veinte escenarios por política, semilla 4080, episodios 1–20.
- Semilla distinta de 4060, usada para el piloto de ajuste fino.
- Pesos congelados: original del entrenamiento rápido, candidata del
  piloto de cinco episodios. Sin actualizaciones durante la comparación.
- Política greedy (epsilon cero), agente ROS en ejecución continua.
- Misma geometría nominal por episodio; cada reset verifica colocación
  y parada y recalibra la referencia odométrica.
- Meta y longitud de trayectoria por pose real de Gazebo; colisión por
  LiDAR completo respecto al centro <0,13 m; meta <0,15 m.
- Cinco acciones, periodo 0,2 s y máximo 300 pasos (60 s simulados).
- Mismos parámetros de ruido y modelo físico. Dominio ROS y partición
  Gazebo propios de cada política.
- Primero se ejecuta el lote original y después el de la candidata.
  Solo se reintentan errores de infraestructura, no colisiones ni
  tiempos agotados válidos. Los incidentes se conservan aparte.

Se verifican hashes de pesos, mundo, modelo y código del controlador,
estado, sensores, gestor y monitor. El lanzador comprueba que se cargó
el monitor basado en pose real y el agente sincronizado con estados
nuevos, evitando instalaciones antiguas. Al terminar se verifica de
nuevo la fuente de pose de cada resultado y la igualdad de escenarios.

El agregado exige muestras completas sin duplicados, empareja por ID
de episodio y calcula los cuatro casos: meta de ambas, solo original,
solo candidata y ninguna. Pasaron dos pruebas de emparejamiento y las
cinco pruebas existentes de métricas y lotes.

## Archivos y reanudación

`protocolo.json` conserva configuración y hashes. `original/` y
`candidata/` guardan copias de pesos, progreso persistente, resumen,
resultados por UUID, trayectorias y decisiones. La evaluación Gym
auxiliar permite reutilizar el gestor de lotes; no sustituye a la
comparación de Gazebo continuo.

Al completarse los dos lotes se generan `comparacion.json`,
`comparacion.csv`, `comparacion.png` e `informe.md` en el directorio raíz.

```bash
bash /mnt/c/ProyectoKairo/scripts/comparar_politicas_gazebo_wsl.sh
```

El comando sin argumentos crea un lote nuevo. Para reanudar este lote:

```bash
bash /mnt/c/ProyectoKairo/scripts/comparar_politicas_gazebo_wsl.sh \
  /mnt/c/ProyectoKairo/resultados/dqn/comparacion_politicas_4080_20261108_123136_J9goVe
```

Conserva todos los resultados válidos, omite un lote ya completo y
rechaza cambios de pesos, parámetros físicos o código. No ejecutar
dos instancias simultáneas sobre el mismo lote.

## Interpretación

Se requieren al menos 14 metas de 20 para alcanzar el 70 % en la muestra
de cada política. El informe final compara exclusivamente los resultados
de Gazebo continuo con pose real. El 50 % histórico del monitor
odometría no constituye una referencia física validada para este lote.

Una ejecución por escenario y política no elimina variabilidad de
física o ruido. La diferencia observada no demuestra por sí sola
superioridad general. La política publicada no se reemplaza de forma
automática después de esta comparación.
