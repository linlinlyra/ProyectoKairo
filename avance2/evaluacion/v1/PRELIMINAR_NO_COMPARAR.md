# Captura preliminar conservada

Contiene doce resultados y dos intentos de infraestructura del aleatorio 9.
En el inicio de ese caso, un retorno aislado a 45 grados (0,149 m frente
a 0,329 y 0,331 m de sus vecinos) generó una falsa condición de colisión.
La medición está documentada en `avance2/diagnostico_inicio/`.

Esta captura motivó el rediseño del controlador y la comprobación de
calidad del escaneo. No se usa en la tabla oficial antes/después: ambos
lotes se ejecutan nuevamente en `v1_validado` y `v2_validado`, con idéntica
validación de retornos aislados y el mismo umbral de colisión de 0,13 m.
No se alteraron las paredes, la física ni los escenarios para resolverlo.
