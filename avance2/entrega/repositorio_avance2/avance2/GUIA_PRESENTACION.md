# Guion de demostración del Avance 2

Duración sugerida: cinco a siete minutos. Las cifras definitivas están en
`resultados/informe_evaluacion.md` y en el reporte de dos páginas.

1. Mostrar el FIS: abrir MATLAB, añadir la carpeta `matlab` al path y ejecutar
   `abrir_difuso_diseno('C:/ProyectoKairo','v2')`. Ajustar la ruta si se usa la
   copia extraída. Identificar tres entradas, dos salidas, 45 reglas y centroide.
   El supervisor temporal se implementa aparte: no forma parte del archivo FIS.
2. Mostrar `diseno/paridad_v2.csv` y `diseno/verificacion_v2.json`: diez entradas,
   errores por debajo del 2 %, cobertura de las 45 combinaciones y 91 pasos del
   supervisor con los mismos modos en MATLAB y Python.
3. Abrir la demostración HTML. Elegir primero «Sin obstáculos» y pulsar
   «Reproducir». Luego comparar «Obstáculo frontal», «Pasillo» y «Obstáculos en U».
   Mostrar las órdenes de velocidad/giro y la transición al seguimiento de borde.
   La animación reconstruye registros reales; no es una grabación de Gazebo.
4. Mostrar la tabla completa antes/después. Explicar los fallos y señalar que
   estancamiento es un indicador temporal: puede activarse durante un rodeo que
   después termina en meta. Los veinte aleatorios son los mismos en ambas versiones.
5. Mostrar `neuronal/curvas_0300.png` y el historial de 1500 episodios. La evidencia
   satisface el adelanto neuronal; no prueba por sí sola el éxito DQN en Gazebo.

Para mostrar Gazebo en vivo, desde la raíz del proyecto en Ubuntu WSL2:

```bash
bash scripts/demostrar_difuso_wsl.sh sin_obstaculos
```

Esperar a que termine el episodio y cerrar con Ctrl+C antes de iniciar otro caso.
También se puede usar `obstaculo_frontal`, `pasillo` u `obstaculos_U`. Los resultados
de esa demostración se guardan aparte y no reemplazan las mediciones oficiales.

Declarar en la presentación que la evaluación usa pose idealizada con ruido y
la misma validación de un retorno LiDAR aislado en los dos lotes. No representa
una prueba del robot físico. El rediseño intenta reducir bloqueos y oscilaciones;
las tablas determinan si funcionó en cada caso, sin prometer una mejora universal.
