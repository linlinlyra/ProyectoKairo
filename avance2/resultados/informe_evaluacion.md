# Evaluación del Avance 2

Dos versiones, los mismos 24 escenarios y 48 UUID distintos. Semilla 4200.
Localización simulada idealizada con ruido; mismo robot, física y validación de scan.

| Versión | Grupo | Metas | Colisiones | Timeout | Casos con estancamiento | Longitud media (m) | Tiempo medio (s) | Cálculo medio (ms) |

| v1 | canonicos |  2/4 |           1 |        1 |                   3      | 1.684              | 31.011          | 6.424 |
| v1 | aleatorios | 13/20 | 5           | 2      | 8                       | 1.676               | 24.711          | 6.951 |
| v1 | todos | 15/24     | 6            | 3      | 11                      | 1.677               | 25.761          | 6.863 |
| v2 | canonicos | 1/4 | 2              | 1      | 2                       | 1.598               | 21.954          | 6.906 |
| v2 | aleatorios | 13/20 | 4           | 3      | 14                      | 2.092               | 32.624          | 6.798 |
| v2 | todos | 14/24      | 6           | 4      | 16                      | 2.010               | 30.846          | 6.816 |

Longitudes y tiempos incluyen todos los resultados, no solo éxitos. Estancamiento es un indicador temporal,
no prueba inequívoca de un mínimo local: un rodeo lento también puede activarlo. La evaluación real de pose
es independiente del ruido de observación. El rediseño se basó en la captura preliminar y reutiliza los casos;
por tanto es un ciclo de desarrollo, no una prueba independiente ni una demostración del 70 % final del DQN.
El supervisor de borde añade memoria de las mismas tres entradas y está separado del Mamdani exportado.
La captura preliminar v1 no se incluye. La validación del retorno aislado es igual en los dos lotes oficiales.
