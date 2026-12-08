# Resultado: el modelo angular todavía no valida cambios entre acciones

Se midieron dos secuencias nuevas usando las cinco acciones originales,
con segmentos de 0,8 s y sin detener el robot entre acciones:

- Secuencia 1: recta, giro cerrado izquierdo, cerrado derecho, suave
  izquierdo, suave derecho (`0,2,4,1,3`).
- Secuencia 2: recta, giro cerrado derecho, cerrado izquierdo, suave
  derecho, suave izquierdo (`0,4,2,3,1`).

Cada secuencia duró 4 s simulados y tuvo reset inicial independiente en
el centro de la arena. Se mantuvieron los obstáculos fuera de la zona
central. DQN y monitor de navegación estuvieron desactivados.

El modelo angular se congeló antes de capturar estos datos. Se conservaron
sus velocidades internas entre acciones y se aplicaron tau, ganancia y
retardo según el signo del nuevo objetivo. No se reajustaron parámetros.
Para arcos suaves se probaron los parámetros del mismo signo obtenidos
con giros cerrados; esta extensión era una hipótesis por validar.

## Resultados

| Secuencia | Muestras | RMSE ideal (rad) | RMSE modelo (rad) | Error máximo del modelo (rad) |
|---|---:|---:|---:|---:|
| 1 | 55 | 0,438 | 0,415 | 0,806 |
| 2 | 59 | 0,356 | 0,148 | 0,308 |

Se exigió en ambas secuencias RMSE ≤0,15 rad, máximo ≤0,30 rad y RMSE
menor que con cinemática ideal. Ninguna satisface todos los criterios.
La segunda queda cerca del límite máximo; la primera presenta una
discrepancia importante después de invertir el giro.

La figura muestra que el arranque inicial de giro se predice mejor que
la inversión posterior. El robot mantiene durante más tiempo parte de
su giro anterior. El modelo de primer orden ajustado desde reposo no
describe de forma suficiente esta respuesta al cambiar de acción.
Son dos pruebas individuales: no identifican una causa física única.

**No se integra este modelo como dinámica validada en Gymnasium ni se
reentrena todavía con esos parámetros.** No hay una nueva tasa de éxito
de navegación. Los pesos y el modelo físico siguen intactos.

## Evidencia

Directorio: `transiciones_20261108_092639_cKs4vZ/`.

- `modelo_angular_congelado.json`: copia exacta de los parámetros previos.
- `modelo_evaluado.sdf`: mismo SHA-256 que el usado para ajustarlos.
- `secuencia_1/` y `secuencia_2/`: manifiestos, órdenes con sus tiempos y
  CSV de pose real y odometría. Cobertura final: 3,969 y 3,982 s.
- `validacion.json`, `informe.md` y `transiciones.png`: análisis sin ajuste.
- Dos pruebas sintéticas pasaron: equivalencia con la solución analítica
  de un escalón y continuidad de velocidad al invertir el objetivo.

El análisis se ejecutó después de la captura; no se repitieron las
secuencias para obtener estas métricas. El registro de lanzamiento
conserva que la primera llamada al analizador ocurrió antes de que su
archivo estuviera disponible. La captura completa se preservó y se
analizó después correctamente.

## Próximo trabajo

Medir por separado el frenado angular y la inversión, con varios tiempos
de permanencia y en ambos sentidos. Distinguir la respuesta al acelerar
de la respuesta al frenar antes de proponer un modelo con memoria más
adecuado. Reservar secuencias nuevas para contrastarlo; si se usa este
lote para ajustarlo, deja de ser una validación independiente.

La dinámica lineal y la deriva odométrica completa también tendrán que
considerarse antes de un entrenamiento con transferencia fiable.

## Reproducir

```bash
bash /mnt/c/ProyectoKairo/scripts/medir_transiciones_wsl.sh
```

Para repetir solo el análisis del lote existente:

```bash
~/kairo_gym_venv/bin/python /mnt/c/ProyectoKairo/scripts/validar_transiciones.py \
  /mnt/c/ProyectoKairo/resultados/dqn/transiciones_20261108_092639_cKs4vZ
```
