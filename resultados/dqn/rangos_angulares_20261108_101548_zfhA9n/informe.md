# Conjunto empírico de respuestas angulares

Se ajustó un triplete por cada una de nueve maniobras previas. Se congeló
el conjunto antes de ejecutar estas dos secuencias nuevas. Cada triplete
se mantiene fijo durante toda una trayectoria; no se cambia por paso.

Rangos descriptivos:

```json
{
  "acceleration": {
    "min": 0.7,
    "max": 1.2
  },
  "braking": {
    "min": 0.4,
    "max": 1.5000000000000002
  },
  "delay": {
    "min": 0.0,
    "max": 0.1
  }
}
```

| Secuencia | Cobertura min–max | Máximo fuera (rad) | RMSE mejor miembro fijo, oráculo (rad) | Anchura media (rad) | Cumple |
|---|---:|---:|---:|---:|---|
| rangos_izquierda | 62.3 % | 0.048 | 0.195 | 0.456 | No |
| rangos_derecha | 83.3 % | 0.001 | 0.159 | 0.446 | No |

Criterio previo, en ambas secuencias: cobertura ≥90 %, máximo fuera
de banda ≤0,15 rad y al menos un miembro fijo con RMSE ≤0,15 rad.

**Resultado:** no cumple el criterio en ambas secuencias.

La envolvente no es un intervalo de confianza ni una probabilidad de
cobertura futura. Se usa una tolerancia numérica de 0,000001 rad.
Su anchura también se informa: cubrir usando una banda
amplia no equivale a predecir con precisión. El mejor miembro es un
oráculo elegido tras ver la pose real; no se usa en el controlador.

Para un entrenamiento experimental se podría elegir uniformemente un
triplete al iniciar el episodio y mantenerlo, conservando su correlación.
Ese muestreo no representa frecuencias físicas estimadas. No se han
integrado estos modelos en Gym ni se han cambiado pesos o parámetros físicos.

Una ejecución por secuencia; nueve ajustes sobre condiciones distintas.
Algunos ajustes pueden tocar los límites de la rejilla; se indican en
`rangos_congelados.json`. Estos mínimos y máximos no son límites físicos
demostrados. Faltan dinámica lineal y odometría completa.
