#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT/ros2_ws/src/kairo_control:$ROOT/entorno_gym${PYTHONPATH:+:$PYTHONPATH}"
for version in v1 v2;do
  "$HOME/kairo_gym_venv/bin/python" "$ROOT/scripts/verificar_paridad_difusa.py" "$ROOT" "$version"
done
python3 "$ROOT/scripts/validar_diagnostico_inicio.py"
