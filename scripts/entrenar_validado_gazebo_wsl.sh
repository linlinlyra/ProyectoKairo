#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/entorno_gym:$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
OUT="${1:-$(mktemp -d "$KAIRO_ROOT/resultados/dqn/ajuste_validado_$(date +%Y%m%d_%H%M%S)_XXXXXX")}"
TOTAL="${2:-10}"
mkdir -p "$OUT"
options=()
if [ -f "$OUT/configuracion.json" ]; then
  options+=(--reanudar)
  cmp "$OUT/modelo_evaluado.sdf" "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf"
  cmp "$OUT/mundo_evaluado.sdf" "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf"
else
  if [ -e "$OUT/politica_inicial.npz" ]; then echo 'Directorio parcial: usar salida nueva' >&2; exit 1; fi
  cp "$KAIRO_ROOT/resultados/dqn/ajuste_gazebo_20261108_111624_n1cw1B/politica_inicial.npz" "$OUT/politica_inicial.npz"
  cp "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf" "$OUT/modelo_evaluado.sdf"
  cp "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf" "$OUT/mundo_evaluado.sdf"
fi
echo "Ajuste con validación: $OUT; total objetivo $TOTAL"
"$HOME/kairo_gym_venv/bin/python" -m unittest discover -s "$KAIRO_ROOT/scripts" -p test_seleccion_gazebo.py -v
export ROS_DOMAIN_ID=98
export GZ_PARTITION="kairo_validado_$$"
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
"$HOME/kairo_gym_venv/bin/python" -m kairo_gym.train_gazebo_validated --salida "$OUT" --episodios "$TOTAL" "${options[@]}"
