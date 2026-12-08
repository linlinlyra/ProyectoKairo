#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
python3 -m unittest discover -s "$KAIRO_ROOT/ros2_ws/src/kairo_control/test" -v
python3 "$KAIRO_ROOT/scripts/preparar_astar.py" "${1:-$KAIRO_ROOT/resultados/astar/piloto_4070_20261108_v2}" "$KAIRO_ROOT" "${2:-ruedas}" "${3:-perfecto,desactualizado}"
