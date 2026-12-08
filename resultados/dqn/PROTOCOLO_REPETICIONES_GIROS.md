# Protocolo de respuesta angular repetida

Objetivo: cuantificar la variabilidad del arranque de los giros cerrados
del DQN y comparar un modelo angular de primer orden con la cinemática
instantánea. No se cambia el modelo físico ni se entrena una política.

1. Tres sesiones independientes de Gazebo. En cada una se miden giros
   a 0,05 m/s con ±1,2 rad/s durante 3 s simulados.
2. Reset y alineación de odometría antes de cada giro, robot inicialmente
   en el centro y seis cilindros fuera de la zona central.
3. Orden izquierda–derecha en sesiones 1 y 3; derecha–izquierda en la 2.
4. Directorios distintos, copia y hash del modelo en cada sesión, UUID
   distinto por ensayo y protección contra sobrescritura.
   Cada sesión utiliza un dominio ROS distinto (151, 152 y 153), además
   de una partición Gazebo propia. El grupo real del proceso de lanzamiento
   se guarda desde dentro de la sesión para cerrarlo correctamente.
5. Captura de pose real y odometría en buffers; después de parar se espera
   la entrega de los mensajes adquiridos durante la maniobra. Solo se
   usan sellos entre el inicio y el final de la orden.
6. Se admiten parejas mundo–odom separadas como máximo 30 ms. Se exigen
   al menos veinte muestras y cobertura hasta 2,85 s; no se relajan los
   umbrales si una ejecución falla.
7. Ajuste por mínimos cuadrados de la orientación real: velocidad angular
   de primer orden con ganancia y posible retardo puro. Búsqueda de tau
   entre 0,02 y 2 s, retardo entre 0 y 0,25 s y ganancia entre 0,5 y 1,5.
8. Para cada sentido se ajusta con dos sesiones y se predice la tercera,
   repitiendo las tres exclusiones. Se informa RMSE de yaw frente al
   modelo ideal y al candidato. Los parámetros individuales también se
   conservan para ver variabilidad y posibles límites de la búsqueda.

Los datos solo describen arranque desde reposo a estas velocidades. No
identifican de forma única inercia, fricción, tau y retardo. La validación
entre repeticiones comprueba consistencia de la misma maniobra, no
generalización a cambios de acción ni navegación alrededor de obstáculos.

El ajuste se verificó recuperando una dinámica sintética conocida para
ambos signos de velocidad angular (`scripts/test_ajuste_angular.py`).

## Ejecución

```bash
bash /mnt/c/ProyectoKairo/scripts/repetir_giros_wsl.sh
```

El lote crea `resultados/dqn/repeticiones_giros_<fecha>_<identificador>/`.
Sus tres subdirectorios conservan muestras y manifiestos. Al completarse,
genera `ajuste_angular.json`, `respuesta_angular.png` e `informe.md`.

## Incidencia del primer intento

El directorio `repeticiones_giros_20261108_084353_r0v9f1` es incompleto:
el registrador detectó que faltaban muestras al final del giro derecho.
Se conserva para trazabilidad y se excluye del ajuste. El registrador se
corrigió para esperar la entrega de mensajes antes de emparejar, y guarda
el CSV incluso si después falla la comprobación de cobertura. No se
trata de una colisión ni de un resultado de navegación del DQN.

El segundo intento, `repeticiones_giros_20261108_085208_X0T54V`, también
es incompleto y se excluye. Su segundo bloque recibió poses incompatibles
con el reset. Se encontró un proceso de la prueba previa todavía activo
en el dominio ROS compartido, se solicitó su cierre y se aisló cada sesión
en un dominio distinto. La mezcla de mensajes es una explicación posible
de esa anomalía; no se usa la traza para estimar la dinámica.

El lote que debe usarse para el ajuste es
`repeticiones_giros_20261108_090612_vMXQuG`, con las tres sesiones aisladas.

En ese lote, el registro original del último giro derecho cubrió hasta
2,81 s y se marcó incompleto. Se conservó el CSV y se repitió únicamente
esa maniobra en `repeticion_3_derecha_reintento_1`, con dominio ROS 154.
El archivo `sustituciones.json` declara esa sustitución; el analizador
rechaza cualquier traza marcada incompleta. Las otras cinco maniobras
válidas no se repitieron. La reanudación del lote conservó las dos
primeras repeticiones completas.

## Resultado del lote válido

Se usaron seis UUID distintos y el mismo modelo físico con SHA-256
`9cb2950ddf1c65791329d717f40ef16522e029f22cb2f4bb1ff5d3538b86d4ef`.
El error angular final observado abarcó de 1,035 a 1,506 rad a izquierda
y de 0,836 a 1,118 rad a derecha.

En la validación entre repeticiones, la media de los seis RMSE angulares
fue aproximadamente 0,13 rad con el modelo candidato frente a 0,82 rad
con la cinemática ideal (reducción de alrededor de 84 % del error de
predicción). Esto no es una mejora medida de la navegación ni una nueva
tasa de éxito de la política.

El ajuste conjunto dio tau de 0,53 s a izquierda y 0,56 s a derecha,
con retardos de 0,14 y 0,07 s y ganancias de 0,836 y 0,919. Son parámetros
descriptivos de estas maniobras, no constantes físicas identificadas de
forma única. Se conservan los ajustes por ensayo y la figura para revisar
la variabilidad. Falta validar transiciones entre acciones, respuesta
lineal y deriva odométrica antes de integrar una dinámica nueva en Gym.

La política y los parámetros físicos permanecieron sin cambios.
