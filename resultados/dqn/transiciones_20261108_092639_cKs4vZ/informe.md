# Validación de transiciones entre acciones

Se usaron las cinco acciones originales en dos secuencias de 4 s,
con segmentos de 0,8 s y sin parar entre segmentos. Modelo angular
congelado a partir de arranques desde reposo; no se reajustó con estas pruebas.

| Secuencia | RMSE ideal (rad) | RMSE modelo (rad) | Error máximo modelo (rad) | Cumple |
|---:|---:|---:|---:|---|
| 1 | 0.438 | 0.415 | 0.806 | No |
| 2 | 0.356 | 0.148 | 0.308 | No |

Ambas secuencias: RMSE <=0.15 rad, máximo <=0.30 rad y RMSE menor que ideal.

El estado de velocidad angular se conserva al cambiar de acción; solo
cambian su objetivo, tau y ganancia según el signo de la orden. El retardo
puro se aplica a cada cambio de objetivo. Para los arcos suaves se usan
los parámetros del mismo signo estimados con giros cerrados: esto es una
hipótesis que estas pruebas contrastan, no una calibración previa.

**Resultado:** no cumple el criterio de validación; no integrar este modelo como dinámica validada.

La pose real es referencia de análisis, no entrada de la red. No se
modificaron pesos ni se midió una nueva tasa de éxito de navegación.
La respuesta lineal y la deriva odométrica completa siguen fuera de este
modelo angular. Solo hay una ejecución por secuencia.
