#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/entorno_gym:$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
OUT="$(mktemp -d "$KAIRO_ROOT/resultados/dqn/entorno_gazebo_$(date +%Y%m%d_%H%M%S)_XXXXXX")"
echo "Lote: $OUT"
cp "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf" "$OUT/modelo_evaluado.sdf"
cp "$KAIRO_ROOT/modelos/dqn/politica.npz" "$OUT/politica_inicial.npz"
"$HOME/kairo_gym_venv/bin/python" -m unittest discover -s "$KAIRO_ROOT/scripts" -p test_entorno_gazebo.py -v
export ROS_DOMAIN_ID=200
export GZ_PARTITION="kairo_gym_real_$$"
cleanup() {
  if [ ! -f "$OUT/launch.pid" ]; then return; fi
  group="$(cat "$OUT/launch.pid")"
  if [[ ! "$group" =~ ^[0-9]+$ ]]; then return; fi
  kill -INT -- "-$group" 2>/dev/null || true
  sleep 2
  kill -TERM -- "-$group" 2>/dev/null || true
}
trap cleanup EXIT
setsid -f bash -c 'echo $$ > "$1"; shift; exec "$@"' _ "$OUT/launch.pid" ros2 launch kairo_control kairo.launch.py "proyecto:=$KAIRO_ROOT" "salida:=$OUT/simulacion" headless:=true monitor:=false dqn:=false >"$OUT/launch.log" 2>&1
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/verificar_entorno_gazebo.py" "$OUT" "$OUT/politica_inicial.npz"
