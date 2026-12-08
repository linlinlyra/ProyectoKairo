# Continuación desde el checkpoint 10 hasta 20 episodios

Esta fase conserva las redes online/objetivo, Adam, replay y RNG del último
checkpoint del ajuste validado de diez episodios. No parte del checkpoint
seleccionado 0: ese conserva la referencia, pero no el aprendizaje más reciente.

La salida `resultados/dqn/continuacion_validada_20_20261108` es una copia
independiente del ajuste original, con procedencia en `continuacion.json`.
Se heredan los episodios 1–10 y sus validaciones confirmadas 0, 5 y 10;
solo se ejecutan los episodios de entrenamiento 11–20 y validaciones 15 y 20.
El total acumulado y el número de episodios adicionales se distinguen en
el informe. Los artefactos heredados que describen diez episodios son
registros históricos; `estado.json` e `informe.md` finales describen el total actual.

Se mantienen semilla de entrenamiento 4100, validación 4070, ruido,
acciones, siete observaciones, recompensas, física, learning rate 0,00005
y calendario de epsilon. No se cambia de fuente de localización durante
el aprendizaje: el entorno Gazebo sigue observando odometría de ruedas.
Los experimentos con localización idealizada y reinicio son diagnósticos
separados y no aportan transiciones a este replay.

```bash
bash /mnt/c/ProyectoKairo/scripts/continuar_validado_20_wsl.sh
```

El comando permite reanudar el directorio si se interrumpe, verifica el
modelo/mundo, conserva validaciones ya confirmadas y aplica la selección
por más metas, con empate favorable al checkpoint más antiguo. Después
audita la reanudación completa y genera el informe. No publica pesos.

Veinte episodios de entrenamiento no equivalen a veinte pruebas de éxito.
Los tres escenarios reutilizados de validación solo seleccionan checkpoints.
La semilla 4090 permanece reservada para una prueba independiente con
agente ROS continuo, una vez exista una candidata justificada.
