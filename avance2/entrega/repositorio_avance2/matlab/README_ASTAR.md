# A* y seguimiento con MATLAB en WSL2

La implementación usa `plannerAStarGrid` y `controllerPurePursuit` reales
de MATLAB R2023a. MATLAB corre en Windows; el nodo ROS 2
`kairo_control.agente_astar` corre en WSL. Se intercambian archivos JSON
inmutables por solicitud, con UUID de solicitud y episodio. El nodo solo
ejecuta una respuesta actual del episodio activo y publica en `/cmd_vel`.

El código mantiene separados los tiempos de búsqueda de ruta y de control.
La comunicación por archivos añade latencia: también se registra el tiempo
de pared de transporte más cálculo y la edad del escaneo al enviar cada orden.
La inicialización de Pure Pursuit se hace antes de publicar `listo.json`.

## Mapas y seguimiento

- Rejilla de 0,05 m, coordenadas del mundo entre −1 y 1 m.
- Radio de cilindro de 0,075 m, radio de seguridad del robot de 0,13 m y
  margen adicional de 0,025 m. Búsqueda en cuatro direcciones.
- Mapa perfecto: obstáculos del episodio actual. Mapa desactualizado:
  obstáculos de k−1 de la misma semilla, incluido episodio 0 como primer
  mapa. El inicio y la meta corresponden al episodio actual.
- Pure Pursuit continuo: avance deseado 0,12 m/s, giro máximo 1,2 rad/s y
  anticipación 0,18 m. Se ordena cero al quedar a menos de 0,12 m de la meta
  **según la localización observada**. La llegada del monitor se verifica
  independientemente con pose real y umbral de 0,15 m.
- La localización procede de ruedas y usa el mismo ruido añadido del nodo
  `estado` (0,005 m y 0,01 rad). `pose_observada` se añadió al diagnóstico;
  no cambia las siete entradas del DQN. A* dispone además de su mapa.
- Un mapa sin ruta produce orden cero. No se vacían las celdas del inicio
  o meta ni se elimina el episodio del denominador.

## Ejecutar un piloto nuevo

En Ubuntu WSL, crear una salida que no exista:

```bash
bash /mnt/c/ProyectoKairo/scripts/preparar_astar_wsl.sh \
  /mnt/c/ProyectoKairo/resultados/astar/MI_PILOTO
```

Este preparador genera tres casos por modo de la semilla 4070, ya observada
en desarrollo, y ejecuta las pruebas ROS. Después, en PowerShell:

```powershell
& 'C:\Program Files\MATLAB\R2023a\bin\matlab.exe' -batch "addpath('C:/ProyectoKairo/matlab'); servicio_astar('C:/ProyectoKairo/resultados/astar/MI_PILOTO');"
```

Esperar a que aparezca `listo.json` en esa carpeta. En otra terminal WSL:

```bash
bash /mnt/c/ProyectoKairo/scripts/piloto_astar_wsl.sh \
  /mnt/c/ProyectoKairo/resultados/astar/MI_PILOTO
```

El script inicia los lotes en dominios ROS y particiones Gazebo separados,
usa el monitor común de pose real y cierra MATLAB mediante el archivo
`detener`. Solo un controlador puede estar habilitado: el launch rechaza
`dqn:=true` junto con `astar:=true`. El gestor pausa y libera el publicador
del agente A* antes de mover entidades, igual que hace con el DQN.

## Salidas y límites

`protocolo.json`, `rutas.json`, `acciones_MODO.jsonl`, solicitudes y
respuestas, resultados por UUID, `episodios.csv`, `auditoria.json`,
`rutas_y_trayectorias.png` e `informe.md` conservan la evidencia. Un error
del servidor o un timeout de MATLAB se trata como infraestructura, no como
una colisión de la política. El watchdog ordena cero y no acepta respuestas
de otro episodio o escaneos de más de 0,6 s.

El piloto no sustituye las diez pruebas por modo del avance ni las veinte
por método de la comparación final. Las órdenes son continuas y A* recibe
un mapa explícito; eso debe declararse al compararlo con el DQN. La semilla
4090 sigue reservada. El mapa perfecto no implica localización perfecta.

## Diagnóstico de la fuente de localización

Para preparar solo tres mapas perfectos con localización idealizada,
crear una carpeta nueva y pasar la fuente y los modos explícitamente:

```bash
bash /mnt/c/ProyectoKairo/scripts/preparar_astar_wsl.sh \
  /mnt/c/ProyectoKairo/resultados/astar/MI_DIAGNOSTICO mundo_idealizado perfecto
```

Se inicia MATLAB con esa carpeta y se ejecuta el mismo piloto pasando su
ruta. El script lee `fuente_pose` y `modos_evaluados` del protocolo; por
defecto siguen siendo ruedas y ambos modos. El diagnóstico usa pose del
mundo con el mismo ruido y se conserva separado de la referencia de
ruedas. No se presenta como localización de encoders ni como resultado
del robot real. Los resultados de `idealizado_4070_20261108_v2` se comparan
con los mapas perfectos del piloto de ruedas mediante
`scripts/comparar_fuentes_astar_wsl.sh`.

Referencias oficiales:
[plannerAStarGrid](https://www.mathworks.com/help/nav/ref/plannerastargrid.html),
[controllerPurePursuit](https://www.mathworks.com/help/robotics/ref/controllerpurepursuit-system-object.html).
