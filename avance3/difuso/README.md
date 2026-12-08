# Control difuso Mamdani

[Diseño en MATLAB](../../matlab/disenar_difuso.m) · [Archivo FIS v1](../../avance2/diseno/kairo_difuso_v1.fis) · [Configuración ROS v1](../../ros2_ws/src/kairo_control/config/difuso_v1.json) · [Nodo ROS](../../ros2_ws/src/kairo_control/kairo_control/controlador_difuso.py)

La comparación usa v1, la referencia elegida al final del Avance 2. Ambos casos comparten las reglas Mamdani. El modo discreto proyecta la salida continua a la acción más próxima entre las cinco de DQN usando la distancia normalizada por 0,15 m/s y 1,5 rad/s.

```bash
bash avance3/evaluar_wsl.sh difuso_continuo
bash avance3/evaluar_wsl.sh difuso_discreto
```
