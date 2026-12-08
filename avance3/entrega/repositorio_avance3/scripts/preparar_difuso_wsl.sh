#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT/ros2_ws/src/kairo_control:$ROOT/entorno_gym${PYTHONPATH:+:$PYTHONPATH}"
"$HOME/kairo_gym_venv/bin/python" -c 'import skfuzzy, scipy, networkx; print("scikit-fuzzy", skfuzzy.__version__); print("scipy", scipy.__version__); print("networkx", networkx.__version__)'
