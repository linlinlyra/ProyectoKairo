# Proyecto Kairo — Avance 2

Entrega reproducible del controlador difuso de navegación reactiva.

- [Reporte técnico de dos páginas](reporte/Avance2_Kairo.pdf).
- [Demostración offline](demostracion.html), con datos reales registrados en Gazebo.
- [Guía completa y requisitos](avance2/README.md).
- [Tabla antes/después](avance2/resultados/tabla_antes_despues.csv).
- [Auditoría de 48 ejecuciones](avance2/resultados/resumen.json).
- [Evidencia DQN de 300 episodios](avance2/neuronal/curvas_0300.png).

Se requiere Ubuntu WSL2, ROS 2 Lyrical, Gazebo Jetty y MATLAB con Fuzzy Logic
Toolbox para regenerar el diseño. MATLAB no se necesita para ejecutar el nodo.
La ejecución usa el entorno virtual ~/kairo_gym_venv y el workspace ~/kairo_ws;
la guía explica las condiciones y comandos. Ajustar la ruta de proyecto si se
extrae en otra carpeta. Los archivos JSON/CSV conservan la procedencia original;
los analizadores resuelven las evidencias dentro de la copia extraída.

La evaluación usa localización idealizada con ruido, no encoders de un robot
físico. Las capturas preliminares están identificadas y excluidas de la tabla
oficial. Los casos conocidos de desarrollo no son una prueba independiente
del DQN ni la comparación final de cinco métodos.

Mallas TurtleBot3 de ROBOTIS: se incluye su licencia original en
LICENCIA_TURTLEBOT3.txt. El resto corresponde al trabajo del proyecto.
No se incluyeron cachés, paquetes instalados ni credenciales.
