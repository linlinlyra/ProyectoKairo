#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/entorno_gym:$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/auditar_continuacion.py" \
  "$KAIRO_ROOT/resultados/dqn/continuacion_validada_20_20261108" \
  "$KAIRO_ROOT/resultados/dqn/ajuste_validado_20261108_134719_wtNBu0" "$KAIRO_ROOT"
