# Modelo angular con aceleración y frenado limitados

Se ajustó con nueve maniobras previas y se congeló antes de ejecutar
dos secuencias nuevas con las cinco acciones originales. No se usaron
estas secuencias para seleccionar ni reajustar parámetros.

Parámetros congelados:

```json
{
  "acceleration": 1.1,
  "braking": 1.4000000000000001,
  "delay": 0.15000000000000002
}
```

| Secuencia | RMSE ideal | RMSE primer orden | RMSE limitado | Máximo limitado | Cumple |
|---|---:|---:|---:|---:|---|
| nueva_izquierda | 0.552 | 0.618 | 0.176 | 0.303 | No |
| nueva_derecha | 0.396 | 0.088 | 0.190 | 0.328 | No |

Errores en radianes. Criterio previo: ambas secuencias con RMSE ≤0,15,
máximo ≤0,30 y mejora sobre la cinemática ideal.

**Resultado:** no cumple el criterio en ambas secuencias; no declarar dinámica validada.

El modelo conserva velocidad angular al cambiar de acción, frena hasta
cero antes de acelerar en el nuevo sentido y aplica un retardo común.
Ganancia fija 1; límites compartidos entre sentidos. Paso numérico 5 ms.

Una ejecución por secuencia. No identifica parámetros físicos únicos
ni explica toda la variabilidad. No modifica el modelo físico, Gym,
los pesos ni la evaluación formal de navegación. Falta la respuesta
lineal y la evolución de odometría respecto a la pose real.
