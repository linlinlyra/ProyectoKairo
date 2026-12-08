# Diferencia de odometría que conviene aislar antes de otro entrenamiento largo

Esta nota documenta una revisión de compatibilidad. No modifica la fase
de entrenamiento/validación en curso ni invalida sus registros.

## Qué dice el documento del proyecto

La tabla del DOCX del proyecto distingue tres columnas: en Gazebo indica
`/odom`; en el entorno rápido, posición/orientación exactas con ruido
añadido; en el robot real, encoders y MPU6050. No especifica en esa tabla
si `/odom` simulado debe proceder de ruedas o de la pose del mundo.
La frase sobre pose exacta pertenece a la columna del entorno rápido,
no debe atribuirse por error a la columna de Gazebo.

## Diferencia entre plugins

El código oficial de `gazebo_ros_diff_drive` para ROS 2 en Gazebo Classic
admite encoders o mundo y toma como predeterminado el valor 1, que su
enumeración identifica como WORLD. Es una propiedad de ese plugin, no
una garantía sobre cualquier simulación Humble ni una exigencia del DOCX.
[Fuente oficial ROS](https://raw.githubusercontent.com/ros-simulation/gazebo_ros_pkgs/ros2/gazebo_plugins/src/gazebo_ros_diff_drive.cpp).

El `DiffDrive` de Gazebo Sim 10 calcula odometría a partir de posiciones
de articulaciones de las ruedas. Es el sistema que usa el modelo WSL
actual. Por tanto, `/odom` puede acumular error respecto al movimiento
real si hay discrepancias de contacto o deslizamiento.
[Fuente oficial Gazebo Sim 10](https://raw.githubusercontent.com/gazebosim/gz-sim/gz-sim10/src/systems/diff_drive/DiffDrive.cc).

Gazebo Sim 10 también ofrece `OdometryPublisher`, que obtiene pose del
mundo y publica odometría. Es una fuente diferente de localización
simulada, no una corrección de la integración de encoders.
[Fuente oficial del sistema](https://raw.githubusercontent.com/gazebosim/gz-sim/gz-sim10/src/systems/odometry_publisher/OdometryPublisher.cc).

## Relación con los datos locales

Las mediciones previas del proyecto detectaron diferencias entre
odometría y pose real que crecen durante los giros. El entorno rápido
no incluye esa deriva acumulada en su pose observada. Esto es una
brecha de observación adicional a la respuesta lenta de los motores.
No demuestra por sí sola que sea la única causa del bajo éxito.

## Experimento siguiente posible

Comparar por separado dos configuraciones, conservando la física,
política original y siete observaciones:

1. A: odometría de ruedas actual, con ruido añadido como hasta ahora.
2. B: localización simulada obtenida del mundo, publicada como otra
   fuente de odometría y con el mismo ruido declarado en el estado.

B representa un sensor de localización idealizado en simulación. Debe
identificarse expresamente como tal: expone información del mundo a la
localización del controlador y no puede presentarse como odometría de
encoders, ni como una mejora demostrada del robot real. No debe mezclarse
con los resultados de A ni introducirse a mitad de un entrenamiento.

La diferencia entre A y B permitiría estimar cuánto perjudica la deriva
de localización, manteniendo el monitor independiente de pose real en
ambos casos. Como alternativa más próxima al robot físico, puede
investigarse la fusión de encoders e IMU, pero requiere implementación
y verificación propias; todavía no se ha realizado.

Si se prueba B, el ruido debe añadirse una sola vez y conservar sus
unidades y desviaciones. El modelo actual y sus resultados permanecen
como referencia. Ninguna de estas opciones se adopta automáticamente
por la existencia de esta nota.
