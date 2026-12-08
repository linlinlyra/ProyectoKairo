# Diagnóstico de localización

El estado ROS admite `fuente_pose:=ruedas` (predeterminado) y
`fuente_pose:=mundo_idealizado` (solo experimento). La primera opción conserva
la transformación de `/odom` al mundo que se calibra al colocar el robot.
La segunda toma exclusivamente la transformación de `Kairo` del marco
`arena_2x2` en `/kairo/poses_mundo`, sin volver a aplicar la transformación
de ruedas. No modifica `/odom`, el modelo SDF ni el monitor.

En ambas opciones se usan los mismos rangos, siete observaciones, ruido
de posición de 0,005 m y de yaw de 0,01 rad, añadido una vez, y política
original congelada. El estado selecciona la pose más próxima al escaneo
y conserva las comprobaciones de antigüedad y desfase.

Desde Ubuntu WSL:

```bash
bash /mnt/c/ProyectoKairo/scripts/ablacion_localizacion_wsl.sh
```

El script ejecuta tres escenarios de validación ya observados (4070),
primero con ruedas y después con localización idealizada. Cada lote tiene
su dominio ROS y partición Gazebo. Guarda protocolo con hashes, pesos,
trayectorias, resultados y `deriva.jsonl`; al terminar genera
`comparacion.json` e `informe.md`. Para reanudar se pasa el directorio
creado como primer argumento; un cambio de código, modelo o pesos obliga
a crear otro directorio. No se repiten resultados válidos.

El registrador solo se suscribe: mide la separación entre ruedas
alineadas al inicio y pose real con muestras separadas como máximo 60 ms.
Es una medición aproximada con ese margen temporal, no error de sensores
perfectamente sincronizados. El informe excluye muestras de reinicios o
UUID que no terminaron en un resultado válido.

La alternativa idealizada expone información del mundo al controlador.
Representa localización simulada idealizada, no fusión de encoders e IMU,
ni una solución demostrada para el robot físico. Las dos trayectorias
pueden divergir, por lo que comparar sus máximos de deriva tampoco mide
la precisión relativa de dos sensores. Se necesita repetición y una
muestra mayor para atribuir cambios de éxito a una causa con confianza.

Estos seis episodios son diagnósticos; no sustituyen las veinte pruebas
independientes exigidas ni consumen la semilla reservada 4090. La
configuración por defecto continúa usando ruedas y los pesos publicados
permanecen iguales.
