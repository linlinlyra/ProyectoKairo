# Evaluación del DQN en 20 episodios de Gazebo

El lote compara la política seleccionada con los mismos 20 escenarios
de la prueba Gymnasium: semilla geométrica 2027, episodios 1 a 20 y
epsilon cero. Los resultados definitivos están en el directorio
`evaluacion_gazebo_2027_001` cuando `progreso.json` indica `completo`.

## Ejecutar o reanudar

En Ubuntu WSL2, sin abrir un launch manual adicional para este lote:

```bash
bash /mnt/c/ProyectoKairo/scripts/evaluar_dqn_20_wsl.sh
```

El script inicia su propio Gazebo sin interfaz, bridge, sensores, estado,
monitor y DQN. Usa una partición Gazebo y el dominio ROS 86 para separar
la prueba de las sesiones manuales del dominio 0. No ejecutar dos lotes
simultáneos con el mismo dominio.

Para una nueva repetición independiente:

```bash
bash /mnt/c/ProyectoKairo/scripts/evaluar_dqn_20_wsl.sh \
  /mnt/c/ProyectoKairo/resultados/dqn/evaluacion_gazebo_2027_002
```

Al reutilizar un directorio, se conservan los episodios ya registrados y
se continúa con los restantes. No se mezcla el lote con otro tamaño,
semilla o hash de política. Con otro directorio se crea una copia nueva
de la política que esté publicada en `modelos/dqn/politica.npz`.

## Integridad del protocolo

`politica_evaluada.npz` es una copia fija tomada antes del primer episodio.
Su SHA-256 se registra en los resúmenes. El agente la carga una sola vez
para todo el lote y no realiza actualizaciones ni exploración.

Cada episodio se genera con la pareja (2027, número de episodio). El
gestor detiene al robot, coloca las entidades, comprueba las poses,
recalcula el marco de odometría y reinicia el ruido. El monitor inicia
la evaluación cuando hay datos disponibles y la finaliza por meta,
colisión o 300 pasos de 0,2 s. El lote espera la parada antes del siguiente
reset.

Una colisión o un tiempo agotado válidos se cuentan una sola vez y no se
repiten para mejorar el resultado. Los errores de servicio, datos o
infraestructura se conservan en el registro y permiten hasta dos intentos.
Si falla la comprobación de parada después de guardar un resultado válido,
se interrumpe el lote; no se repite ese resultado de política.

La comparación usa las mismas distribuciones de ruido en ambos entornos.
Las muestras aleatorias de ROS y Gymnasium no son idénticas y Gazebo añade
dinámica física. El informe describe la brecha observada sin atribuir
automáticamente cada diferencia a una causa concreta.

## Archivos de salida

En `resultados/dqn/evaluacion_gazebo_2027_001`:

| Archivo | Contenido |
|---|---|
| politica_evaluada.npz | Pesos fijos usados en todos los episodios |
| evaluacion_gym.json | Referencia Gymnasium con esos pesos y semilla 2027 |
| progreso.json | Estado, episodios completados e incidencias |
| resumen.json | Agregados y brecha de éxito Gymnasium menos Gazebo |
| episodios.csv | Métricas de cada episodio válido |
| comparacion_gym_gazebo.csv | Comparación pareada por número de episodio |
| informe.md | Informe final, generado al completar los 20 episodios |
| comparacion.png | Figura de resultados y tiempos |
| simulacion/evaluaciones/dqn/ | JSON, trayectoria y decisiones por ejecución |
| launch.log | Registro del simulador y nodos ROS |

La latencia media global está ponderada por el número de decisiones de
cada episodio. Se reportan longitud y tiempo para todos los episodios y
por separado para los éxitos; así los fracasos breves no aparentan ser
rutas más eficientes. Los tiempos son de simulación, no de pared.

El criterio de al menos 70 % solo se marca tras reunir la muestra completa
de 20 resultados válidos. Los errores de infraestructura no se cuentan
como fracasos del DQN ni se ocultan: permanecen en el registro del lote.

Si se necesita regenerar el informe desde un lote completo:

```bash
source ~/kairo_gym_venv/bin/activate
python /mnt/c/ProyectoKairo/scripts/informe_lote_dqn.py \
  /mnt/c/ProyectoKairo/resultados/dqn/evaluacion_gazebo_2027_001
```

Este lote evalúa únicamente al DQN. La comparación final de cinco casos
con A* perfecto, A* desactualizado, difuso continuo y difuso discretizado
requiere implementar y evaluar esos controladores con la misma semilla.
