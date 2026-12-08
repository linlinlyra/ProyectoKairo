#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT/ros2_ws/src/kairo_control:$ROOT/entorno_gym${PYTHONPATH:+:$PYTHONPATH}"
"$HOME/kairo_gym_venv/bin/python" "$ROOT/scripts/verificar_paridad_difusa.py" "$ROOT" "${1:-v1}"
python3 -m unittest discover -s "$ROOT/ros2_ws/src/kairo_control/test" -v
