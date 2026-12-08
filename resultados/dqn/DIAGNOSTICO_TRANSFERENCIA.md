# Diagnóstico de transferencia del DQN

Se conservaron los pesos y el lote original: 10/20 éxitos en Gazebo y
17/20 en Gymnasium. Este análisis no es una nueva evaluación ni mejora
la tasa medida.

## Qué se hizo

Se reprodujeron los veinte escenarios con los mismos pesos y semillas de
ruido del evaluador Gymnasium. Se superpusieron esas trayectorias con la
odometría alineada al mundo del lote Gazebo. También se recalculó el
LiDAR geométrico a la pose de odometría más próxima al instante del scan
(solo muestras separadas como máximo 30 ms).

La figura está en
`evaluacion_gazebo_2027_001/trayectorias_transferencia.png`, y las medidas
por episodio en `evaluacion_gazebo_2027_001/diagnostico_transferencia.json`.

## Hallazgos y límites

- Los siete casos adicionales que fallan al pasar a Gazebo son 4, 9, 12,
  17, 18, 19 y 20. Las curvas permiten localizar dónde divergen las rutas.
- En los episodios 10 y 18, Gazebo termina tras recorrer aproximadamente
  0,079 m. Por tanto, conviene revisar primero el arranque y los giros,
  además de la navegación alrededor de cilindros.
- Las distancias mínimas de LiDAR y las reconstruidas desde odometría
  presentan diferencias. No es una medida aislada del error del sensor:
  incluye errores de odometría, sincronización y representación geométrica.
- Sensor, emulación, estado y agente funcionan con temporizadores separados.
  El estado carece de sello temporal de adquisición y el agente mide su
  frescura desde la recepción. Esto impide medir con precisión la edad total
  de la observación usada por cada decisión a partir del lote existente.
- La latencia media de inferencia fue 0,433 ms frente a un periodo de
  control de 200 ms. Eso no mide el retraso completo sensor-actuador.

No hay evidencia suficiente para atribuir todas las colisiones a una sola
causa ni para elegir parámetros de aleatorización dinámica fiables.

## Próxima intervención propuesta

Antes de reentrenar, instrumentar una ejecución diagnóstica con: sello del
scan de origen, estado exacto usado, acción, instante de publicación,
odometría y pose real del modelo. Comparar velocidad lineal y angular
medidas con las órdenes, y contrastar LiDAR a pose real en lugar de usar
solo odometría. Usar escenarios de diagnóstico distintos de los veinte
casos de prueba para ajustar el modelo.

Después, corregir los desajustes demostrados y entrenar una política nueva
en un directorio separado. Seleccionarla con escenarios de validación y
evaluarla una sola vez en una muestra de prueba nueva, manteniendo también
la muestra 2027 como comparación histórica. El requisito sigue siendo
al menos 14 éxitos de 20 en Gazebo; aún no se ha cumplido.

## Reproducción

Desde Ubuntu WSL, con el paquete Gym instalado:

```bash
~/kairo_gym_venv/bin/python \
  /mnt/c/ProyectoKairo/scripts/diagnosticar_transferencia.py \
  /mnt/c/ProyectoKairo/resultados/dqn/evaluacion_gazebo_2027_001
```

Este comando analiza archivos locales y no inicia Gazebo ni cambia pesos.
