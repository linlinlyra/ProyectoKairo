# Piloto completado y reanudación verificada

Directorio: `ajuste_gazebo_20261108_111624_n1cw1B/`.

Se completaron cinco episodios de ajuste fino directamente en Gazebo,
con semilla 4060: 756 transiciones y 693 actualizaciones Adam. Resultado
de entrenamiento: una meta, tres colisiones y un tiempo agotado real
de 300 pasos (60 s simulados). La ejecución completa duró aproximadamente
8 min 42 s de pared, sin incluir los intentos previos interrumpidos.

Son episodios de entrenamiento con exploración cercana a 0,1. No son
una evaluación independiente ni demuestran el criterio de 70 % del
proyecto. La disminución de pérdida tampoco demuestra mejora de navegación.

## Guardado y comprobaciones

- `politica_actual.npz`: candidata ajustada; pesos diferentes a la inicial.
- `checkpoint_actual.pt`: redes, Adam, replay y RNG al terminar episodio 5.
- `historial.csv` y cinco CSV de transiciones: 756 pasos comprobados.
- `verificacion_checkpoint.json`: igualdad exacta de redes, optimizador,
  replay y sus contadores; mismo siguiente minibatch tras restaurar.
- `auditoria_piloto.json`: retornos, scans únicos, flags terminales y
  cambios de pesos. Edad máxima de scan: 0,179 s.
- `estado_fin_piloto.json` y `politica_fin_piloto.npz`: copias anteriores
  a la comprobación de reanudación.
- `verificacion_reanudacion.json`: reanudación de un lote ya completo
  sin nuevos episodios; checkpoint idéntico por hash, mismos pesos de
  candidata y cinco filas de historial. Esta comprobación no inició Gazebo.

La política publicada `modelos/dqn/politica.npz` conserva su hash original
`4b1b3e2db07906db96eb569c55494ff6543b539dcdeb7514a5ca3ceb7269cbfd`.
El modelo físico tampoco se modificó.

Pasó la prueba de checkpoint tras una actualización Adam sintética y
las 18 pruebas ROS de gestor, estado y monitor. El entorno de entrenamiento
usa colas mayores de sensores para conservar ráfagas de los pasos físicos;
las demás aplicaciones conservan el QoS del gestor por defecto.

Antes del lote completo hubo dos intentos interrumpidos por adquisición
no alineada en step/reset. Se conservaron los registros y se reanudó desde
el checkpoint confirmado; no se contaron como episodios ni colisiones.
La interrupción del chat ocurrió después y no detuvo el entrenador.

## Continuar

La guía del entrenador está en `entorno_gym/AJUSTE_GAZEBO.md`. Para ampliar
el total conservando estado de aprendizaje:

```bash
bash /mnt/c/ProyectoKairo/scripts/ajustar_dqn_gazebo_wsl.sh \
  /mnt/c/ProyectoKairo/resultados/dqn/ajuste_gazebo_20261108_111624_n1cw1B \
  TOTAL_OBJETIVO
```

Antes de ampliar, corresponde comparar candidata y política original
con epsilon cero en escenarios separados de la semilla 4060. La
evaluación formal debe incluir agente ROS en ejecución continua y
monitor basado en pose real. Los nuevos pesos todavía no se publican
como sustitutos de la política original.
