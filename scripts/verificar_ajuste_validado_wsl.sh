#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/entorno_gym:$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
OUT="$1"
TOTAL="${2:-10}"
# Con todos los episodios y validaciones confirmados no inicia un entorno.
"$HOME/kairo_gym_venv/bin/python" -m kairo_gym.train_gazebo_validated --salida "$OUT" --episodios "$TOTAL" --reanudar
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/informe_ajuste_validado.py" "$OUT"
