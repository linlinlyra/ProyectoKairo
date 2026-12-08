# DQN

[Red y agente de entrenamiento](../../entorno_gym/kairo_gym/dqn.py) · [Entrenador](../../entorno_gym/kairo_gym/train.py) · [Nodo ROS](../../ros2_ws/src/kairo_control/kairo_control/agente_dqn.py) · [Pesos desplegados](../../modelos/dqn/politica.npz)

La red 7 → 64 → 64 → 5 tiene 4997 parámetros. El entrenamiento histórico completó 1500 episodios. El checkpoint del episodio 1000 se eligió en la semilla de validación 2026. La semilla 4090 se reserva para comparar el modelo congelado entre entornos.

El éxito de entrenamiento pasó de 15 % en los episodios 1–100 a 78 % en 501–600. Alcanzó 85 % en 701–800 y cerró con 68 % en 1401–1500. La mejora inicial coincide con el descenso de ε hacia 0,05. La oscilación posterior, junto con la validación de 90 % del checkpoint 1000 frente a 60 % en el 1500, motivó conservar el checkpoint seleccionado por validación. Los porcentajes por bloque provienen de la política de entrenamiento con exploración.

## Comparación con la entrega original

El archivo `dqn_run1.zip` de la copia del Avance 1 contiene 2000 episodios y el mejor checkpoint histórico, del episodio 600. Comparte la arquitectura, el orden del estado y las cinco acciones con Kairo. Su entorno usaba cilindros de radio 0,10 m frente a 0,075 m en el mundo actual, un generador de escenarios distinto y entrenamiento sin ruido de pose. El archivo NPZ original guarda matrices de entrada por salida y el cargador actual usa salida por entrada.

El script [de comparación](comparar_entrega_original.py) transpone las matrices en una copia temporal y verifica la equivalencia de los valores Q antes de evaluar ambos modelos. En Gymnasium actual, semilla 2026, el original obtuvo 13/20 metas y el desplegado 18/20. El [detalle por episodio](../../resultados/avance3/dqn/revision_original.json) usa el mismo entorno y ruido para los dos modelos.

Desde la raíz en WSL:

```bash
~/kairo_gym_venv/bin/python avance3/dqn/evidencia.py
PYTHONPATH=entorno_gym ~/kairo_gym_venv/bin/python -m kairo_gym.evaluate modelos/dqn/politica.npz --seed 2026 --episodios 20
bash avance3/evaluar_wsl.sh dqn
```

El primer comando genera la [gráfica de recompensa, epsilon, éxito y pérdida Huber](../../resultados/avance3/dqn/curvas_entrenamiento.png) desde el historial original. El segundo ejecuta una validación greedy con los pesos guardados. El tercero ejecuta Gymnasium y Gazebo con semilla 4090 y ε=0.
