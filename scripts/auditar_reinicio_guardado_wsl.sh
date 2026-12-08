#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
"$HOME/kairo_gym_venv/bin/python" -m unittest discover -s "$KAIRO_ROOT/scripts" -p test_reinicio.py -v
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/analizar_reinicio.py" "$1"
