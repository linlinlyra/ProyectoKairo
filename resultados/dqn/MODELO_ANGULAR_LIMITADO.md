# Candidato con límites de aceleración y frenado

Se implementó y ajustó un segundo candidato angular con velocidad interna
continua, límites separados al acelerar y frenar y un retardo común.
Ante inversión, primero frena hasta cero y después acelera en el nuevo
sentido. La ganancia estacionaria se fijó en 1 para reducir parámetros.

## Ajuste

Se usaron únicamente las nueve maniobras previas de frenado e inversión,
incluida la repetición extendida. Se conservaron las nueve, también el
frenado lento que no confirmó el umbral en su ventana original.

Selección por mínimos cuadrados de yaw real, con el mismo peso por
maniobra, en una rejilla de límites de 0,3 a 1,8 rad/s² y retardo de 0 a
0,2 s. Resultado:

- Aceleración angular: 1,1 rad/s².
- Frenado angular: 1,4 rad/s².
- Retardo: 0,15 s.

Son parámetros descriptivos, no constantes físicas identificadas de forma
única. La variabilidad no desaparece: por ejemplo, el error de ajuste de
la maniobra de frenado derecho lento sigue cerca de 0,37 rad.

## Validación independiente

Se congelaron los parámetros antes de ejecutar dos secuencias nuevas,
con seis segmentos de 0,4, 1,2, 0,4, 0,4, 0,8 y 0,8 s. Se usaron las
cinco acciones originales; las secuencias invierten el signo de los giros.
Estos datos no se usaron para seleccionar ni reajustar parámetros.

| Secuencia | RMSE ideal (rad) | RMSE primer orden anterior (rad) | RMSE limitado (rad) | Máximo limitado (rad) |
|---|---:|---:|---:|---:|
| Empieza girando a izquierda | 0,552 | 0,618 | 0,176 | 0,303 |
| Empieza girando a derecha | 0,396 | 0,088 | 0,190 | 0,328 |

**Resultado: no pasa la validación.** Se mantuvo el criterio previo de
RMSE ≤0,15 rad, máximo ≤0,30 rad y mejora sobre el ideal en ambas secuencias.
No se relajaron los umbrales después de medir. El candidato mejora sobre
el ideal, pero no mejora consistentemente sobre el modelo anterior.

Solo hay una ejecución por secuencia; no permite demostrar un efecto
estadístico del sentido del giro. El desacuerdo entre repeticiones y
modelos aconseja tratar la variabilidad, no elegir el modelo que mejor
describa una única secuencia.

## Verificación

Tres pruebas pasaron: rampa y velocidad constante con solución conocida,
inversión que conserva velocidad y frena antes de acelerar, y equivalencia
entre predicción vectorizada y predicciones separadas. La validación usa
paso numérico de 5 ms y compara contra pose real. Se verifican el hash
del modelo físico y UUID de validación distintos de los de calibración.

Los pesos, el modelo físico y el entorno Gym no se modificaron. Este
resultado no es una nueva tasa de éxito de navegación y no se presenta
el candidato como una dinámica validada para transferencia.

## Evidencia y reproducción

Directorio `modelo_limitado_20261108_095559_Im7LGS/`: parámetros congelados,
fuentes de ajuste, protocolo, modelos físicos, manifiestos, órdenes,
muestras CSV, `validacion.json`, `informe.md` y `validacion_limitado.png`.

```bash
bash /mnt/c/ProyectoKairo/scripts/modelo_limitado_wsl.sh
```

El comando verifica el predictor, ajusta con los datos existentes, crea
un directorio nuevo y ejecuta dos secuencias de validación en Gazebo.

## Próximo trabajo

Estimar rangos de respuesta a partir de las maniobras individuales y
comprobar si un modelo con variación por episodio cubre los movimientos
observados. Separar la variabilidad del modelo de un error fijo de marco.
La respuesta lineal y la deriva de odometría también deben representarse
antes de considerar fiable una transferencia del entrenamiento rápido.
Reservar datos nuevos para comprobar cualquier candidato reajustado.
