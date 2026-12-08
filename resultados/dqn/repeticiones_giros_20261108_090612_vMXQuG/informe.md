# Repeticiones y respuesta angular

Tres ejecuciones independientes por sentido, con el mismo modelo físico.
La segunda ejecución invierte el orden de los sentidos. Cada ensayo conserva
su manifiesto, CSV y UUID. No se sobrescriben registros de otras ejecuciones.

| Repetición | Sentido | Error yaw final (rad) | tau ajustada (s) | Ganancia | RMSE ideal (rad) | RMSE validación entre repeticiones (rad) |
|---:|---|---:|---:|---:|---:|---:|
| 1 | cerrado_izquierda | -1.035 | 0.40 | 0.852 | 0.755 | 0.215 |
| 1 | cerrado_derecha | 0.836 | 0.78 | 1.074 | 0.703 | 0.087 |
| 2 | cerrado_izquierda | -1.140 | 0.60 | 0.942 | 0.894 | 0.071 |
| 2 | cerrado_derecha | 1.118 | 0.40 | 0.814 | 0.808 | 0.121 |
| 3 | cerrado_izquierda | -1.506 | 1.24 | 0.935 | 1.069 | 0.253 |
| 3 | cerrado_derecha | 0.883 | 0.67 | 0.966 | 0.697 | 0.044 |

El modelo candidato de primer orden se contrasta dejando una repetición
fuera del ajuste en cada sentido. Esto comprueba consistencia entre estas
repeticiones; no valida cambios de acción ni generalización a navegación.

## Parámetros conjuntos

```json
{
  "cerrado_izquierda": {
    "tau_s": 0.53,
    "retardo_s": 0.14,
    "ganancia": 0.8356685078821786
  },
  "cerrado_derecha": {
    "tau_s": 0.56,
    "retardo_s": 0.07,
    "ganancia": 0.9185980410248922
  }
}
```

## Límites

- Solo arranque desde reposo, v=0.05 y w=+/-1.2 durante 3 s.
- Tres repeticiones por sentido; no representan todas las condiciones de navegación.
- Tau, ganancia y retardo no se identifican de forma única con estas trazas.
- No modela error lineal ni deriva completa de odometría; no cambia la política.

El paso siguiente es validar cambios entre acciones y las otras velocidades
antes de incorporar esta dinámica al entrenamiento. La evaluación formal
de navegación sigue pendiente con el monitor de pose real.
