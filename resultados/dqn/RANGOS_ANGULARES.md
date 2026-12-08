# Rangos empíricos de respuesta por episodio

Se ajustó un triplete independiente de aceleración, frenado y retardo a
cada una de las nueve maniobras existentes. Se conservaron los nueve
ajustes, incluido el frenado lento y su repetición adicional. Ninguno
alcanzó los extremos de la rejilla de búsqueda.

| Parámetro | Mínimo de los ajustes | Máximo de los ajustes |
|---|---:|---:|
| Aceleración angular (rad/s²) | 0,7 | 1,2 |
| Frenado angular (rad/s²) | 0,4 | 1,5 |
| Retardo (s) | 0,00 | 0,10 |

Estos son extremos de ajustes, no límites físicos ni intervalos de
confianza. Los parámetros pueden compensarse entre sí y no se identifican
de forma única. Las maniobras corresponden a condiciones distintas; sus
frecuencias no estiman probabilidades de la dinámica real.

La propuesta de muestreo experimental consiste en elegir uno de los
nueve tripletes al comenzar un episodio y conservarlo. Se mantienen
juntos aceleración, frenado y retardo; no se mezclan independientemente.
La función de muestreo pasó la prueba de reproducibilidad, preservación
de tripletes y protección frente a cambios sobre el registro original.
Todavía no se integró ese muestreo en Gym ni se entrenó una política nueva.

## Validación con datos nuevos

Se congeló el conjunto antes de ejecutar dos secuencias nuevas de las
cinco acciones originales, de 4,4 s cada una. Se predijeron nueve
trayectorias completas por secuencia, manteniendo cada triplete fijo.
Se informaron la envolvente min–max, su anchura y el mejor miembro fijo.

| Secuencia | Cobertura empírica min–max | Máximo fuera (rad) | Mejor miembro fijo, RMSE oráculo (rad) | Anchura media (rad) |
|---|---:|---:|---:|---:|
| Empieza girando a izquierda | 62,3 % | 0,048 | 0,195 | 0,456 |
| Empieza girando a derecha | 83,3 % | 0,001 | 0,159 | 0,446 |

**El conjunto no pasó el criterio previo:** en ambas secuencias se exigió
cobertura ≥90 %, máximo fuera ≤0,15 rad y al menos un miembro fijo con
RMSE ≤0,15 rad. La tolerancia numérica para cobertura fue 0,000001 rad.
No se ampliaron las bandas ni se reajustaron parámetros después de ver
estas secuencias.

La cobertura es un recuento descriptivo, no una probabilidad calibrada.
En la secuencia derecha hay salidas pequeñas de la banda, como indica
el máximo de aproximadamente 0,001 rad; por ello cobertura y magnitud
de error deben leerse juntas. Una banda amplia puede cubrir muchas
observaciones sin predecir con precisión.

El mejor miembro es un oráculo seleccionado tras observar toda la
trayectoria real, solo para diagnóstico. Su RMSE no mide la precisión de
un modelo elegido antes del episodio, ni se usa para controlar el robot.
No se cambia de miembro por paso para hacer coincidir la trayectoria.

## Evidencia

`rangos_angulares_20261108_101548_zfhA9n/` conserva los nueve tripletes
con sus UUID y errores de ajuste, copia del modelo físico, protocolo,
manifiestos, órdenes, muestras CSV, `validacion.json`, `informe.md` y
`envolvente_angular.png`. Los dos UUID de validación son diferentes de
los nueve de calibración. Se verificó que el modelo físico y los pesos
no cambiaron. No hay una nueva tasa de éxito del DQN.

```bash
bash /mnt/c/ProyectoKairo/scripts/rangos_angulares_wsl.sh
```

El comando crea un directorio nuevo, ajusta con los registros existentes,
verifica el muestreo y captura dos secuencias independientes para analizar.

## Siguiente avance del proyecto

Preparar un entorno de ajuste fino que ejecute las cinco acciones
directamente en Gazebo y mantenga las siete observaciones originales,
periodo de 0,2 s, recompensas y criterios del proyecto. Reutilizar la
política entrenada como inicialización y conservar los resultados previos.

Primero verificar reset, step, recompensa, colisión y meta con pose real
en pocos episodios. Después entrenar en un directorio separado y evaluar
con escenarios que no se usen para ajustar. El entrenamiento directo
permitirá observar la dinámica de Gazebo sin depender de estos candidatos
como una réplica validada; su coste y rendimiento tendrán que medirse.

Los modelos empíricos quedan como herramientas diagnósticas y posibles
variantes experimentales. La comparación formal de navegación y el
requisito de al menos 70 % en Gazebo siguen pendientes.
