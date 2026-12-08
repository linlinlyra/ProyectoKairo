# Piloto A* con MATLAB y Gazebo

plannerAStarGrid y controllerPurePursuit de MATLAB R2023a; 3 ejecuciones con fuente de pose: mundo_idealizado.
Rejilla de 5 cm; ocupación inflada por cilindro 0,075 + robot 0,13 + margen 0,025 m.
Búsqueda en cuatro direcciones; seguimiento continuo a 0,12 m/s, |ω| ≤1,2 rad/s y lookahead 0,18 m.
Se conserva ruido de pose de 0,005 m y 0,01 rad, añadido una sola vez.
Diagnóstico con localización idealizada del mundo. No es odometría de encoders ni una solución validada para el robot real.

| Mapa | Metas | Colisiones | Tiempo agotado | Sin ruta en el mapa |
|---|---:|---:|---:|---:|
| perfecto | 2/3 | 1 | 0 | 0 |

En mapa desactualizado, el episodio k utiliza solo los obstáculos de k−1 de la misma semilla;
el episodio 0 aporta el primer mapa y no se evalúa. La posición inicial y meta son las del episodio actual.
Si el mapa antiguo bloquea el inicio o la meta, no se borran celdas: se informa sin ruta y se ordena cero movimiento.
Ese fallo de planificación puede terminar por tiempo agotado y permanece en el denominador.

MATLAB y ROS intercambian solicitudes/respuestas JSON con identificadores de episodio y solicitud.
Las respuestas antiguas no se ejecutan; a más de 0,6 s de edad de scan se descartan y el watchdog ordena cero.
El CSV separa tiempo de búsqueda/conversión de ruta, tiempo de Pure Pursuit por ciclo y transporte+cálculo de pared.
La planificación excluye la construcción del mapa; el primer uso puede incluir coste de inicialización de MATLAB.
Cuando no hay ruta se cronometra solo la rama de orden cero: Pure Pursuit no se invoca en esos ciclos.
El monitor mide metas y trayectorias con pose real independiente; colisión por LiDAR al centro <0,13 m.

El CSV compara la última pose observada por el seguidor con la pose real de timestamp más próximo.
Incluye el desfase de ese emparejamiento; no supone que la odometría sea posición real.

Esto es un piloto de tres escenarios ya observados (4070), no cumple todavía las diez pruebas por modo
del avance ni las veinte por método de la comparación final. La semilla reservada 4090 no se utilizó.
No es una comparación formal contra el DQN: A* recibe un mapa explícito y usa órdenes continuas.
Los pesos DQN y la física permanecen iguales. Los parámetros no se reajustaron entre los casos.

Referencias: [plannerAStarGrid](https://www.mathworks.com/help/nav/ref/plannerastargrid.html) y
[controllerPurePursuit](https://www.mathworks.com/help/robotics/ref/controllerpurepursuit-system-object.html).
