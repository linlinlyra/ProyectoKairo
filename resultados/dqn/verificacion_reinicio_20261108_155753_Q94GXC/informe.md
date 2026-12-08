# Verificación del reinicio de episodios

Seis reinicios del escenario 4070/3: dos desde reposo, dos después de giro izquierdo y dos de giro derecho.
Se conserva el gestor original y la física. Cada movimiento previo dura 1,5 s en un centro libre.
Tras el reinicio se ordena cero movimiento; no se ejecuta el controlador DQN ni se evalúa navegación.
La primera acción se calcula fuera de línea con los pesos originales, a partir del estado registrado.

| Ensayo | Condición previa | Posición inicial: error (mm) | Primer scan tras inicio (ms) | Acción calculada | Cumple |
|---:|---|---:|---:|---:|---|
| 1 | reposo | 0.096 | 176.0 | 2 | Sí |
| 2 | giro_izquierda | 0.156 | 179.0 | 2 | Sí |
| 3 | giro_derecha | 0.556 | 177.0 | 2 | Sí |
| 4 | reposo | 0.507 | 178.0 | 2 | Sí |
| 5 | giro_izquierda | 0.421 | 24.0 | 2 | Sí |
| 6 | giro_derecha | 0.068 | 24.0 | 2 | Sí |

Cumplen todas las comprobaciones: 6/6.

Se comprueban velocidad neta mundial <0,005 m/s y giro neto <0,02 rad/s en una ventana de al menos 0,24 s;
velocidades de odometría bajo esos umbrales; antigüedad de ambas poses ≤0,1 s;
posición colocada dentro de 15 mm, orientación dentro de 0,03 rad y desplazamiento residual ≤5 mm
durante 0,8 s sin órdenes de avance. Se exige que no entren escaneos anteriores al reinicio,
primer scan dentro de 0,25 s y edad del primer estado ≤0,3 s. Son criterios diagnósticos declarados, no cambios del gestor.

La ventana de reposo se restringe al segmento continuo posterior a la recolocación, dentro de la tolerancia de pose.
Se excluye el salto de teletransporte y se conserva la duración mínima de 0,24 s; no se trata el salto como movimiento físico.
Las velocidades netas no descartan oscilaciones internas ni exponen el estado interno del plugin de motores.
Las excursiones de pose y las velocidades previas reales se conservan en auditoria.json.
La fase del sensor de 5 Hz no se reinicia al colocar el robot: el tiempo hasta el siguiente escaneo puede variar.
Una primera acción igual no implica estados idénticos, ni trayectorias deterministas.
No se atribuye la colisión histórica a una causa concreta por estos seis ensayos.
No se cambian pesos ni modelo, no se cuenta éxito de navegación y no se usa la semilla reservada 4090.
