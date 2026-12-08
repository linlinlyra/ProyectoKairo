# El reinicio pasó los seis ensayos diagnósticos

Directorio válido: `verificacion_reinicio_20261108_155753_Q94GXC`.
Se probó dos veces desde reposo, dos después de giro izquierdo y dos
después de giro derecho, con preacondicionamientos de 1,5 s. Los giros
previos realmente ocurrieron: sus velocidades angulares netas medidas
fueron aproximadamente +0,88 a +1,00 rad/s y −0,99 a −1,07 rad/s.

Los seis reinicios cumplieron las comprobaciones declaradas de colocación,
reposo, actualidad de poses y observaciones posteriores al reinicio.

- Error de colocación máximo: 0,556 mm.
- Desplazamiento residual máximo durante los primeros 0,8 s sin avance:
  0,566 mm.
- Velocidad neta real máxima en la ventana previa: 0,00176 m/s;
  giro neto máximo: 0,000095 rad/s.
- Primer escaneo: entre 24 y 179 ms después del inicio. La fase del LiDAR
  de 5 Hz no se reinicia al recolocar el robot.
- Edad del primer estado publicado: entre 10 y 60 ms.
- La política original, evaluada fuera de línea sobre cada primer estado,
  eligió la acción 2 en los seis casos. No se ejecutaron esas acciones:
  este ensayo comprobaba el reinicio, no navegación.

Estos resultados no muestran un problema de movimiento residual o datos
anteriores al reinicio en las condiciones ensayadas. No prueban identidad
exacta de las observaciones ni determinismo de las trayectorias, ni
descartan estados internos del motor que no se observan desde las poses.
No permiten identificar la causa de la colisión histórica.

## Correcciones de la instrumentación

La primera captura, `verificacion_reinicio_20261108_155437_0ezOKD`, perdió
muestras en ventanas cortas. Se conservó como registro insuficiente y se
repitió el ensayo ampliando exclusivamente la cola del registrador a 1000.
El gestor y sus colas originales no se modificaron.

La primera auditoría de la segunda captura incluía en tres ventanas el
salto de recolocación, que interpretaba como velocidad física. Esos
resultados no son fallos del robot: se guardaron como
`auditoria_ventana_sin_filtrar.json` e `informe_ventana_sin_filtrar.md`.
Se corrigió el cálculo para usar el segmento continuo ya situado en la
pose solicitada, conservando la duración mínima de reposo de 0,24 s.
La auditoría final es `auditoria.json` y su informe es `informe.md`.
No se relajaron los umbrales de velocidad o colocación.

Tres pruebas del auditor pasaron: exclusión del teletransporte, rechazo
de una ventana demasiado corta después del salto y conservación de
movimiento real al cruzar ±π. La nueva auditoría reutilizó los registros;
no se seleccionaron otras repeticiones por sus resultados.

## Decisión

Se conserva el gestor de episodios sin cambios. No hay evidencia en estos
seis ensayos para corregir el reinicio como causa del bajo éxito del DQN.
La política, el modelo físico y el mundo mantienen sus hashes. Los datos
no cuentan como éxitos de navegación, y la semilla reservada 4090 sigue
sin utilizarse.

Conviene cerrar esta línea diagnóstica por ahora y concentrar el próximo
trabajo en el controlador y su validación, conservando las condiciones
actuales como referencia. Los modelos angulares rápidos ensayados antes
no pasaron su validación; no deben presentarse como una dinámica ya
validada para entrenar una nueva política.
