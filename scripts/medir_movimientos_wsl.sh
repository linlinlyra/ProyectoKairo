#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$HOME/kairo_ws/install/setup.bash"
OUT="${KAIRO_MOV_OUT:-$KAIRO_ROOT/resultados/dqn/movimientos_$(date +%Y%m%d_%H%M%S)}"
if [ -e "$OUT/modelo_evaluado.sdf" ]; then
  echo "El directorio ya contiene un ensayo: $OUT" >&2
  exit 1
fi
mkdir -p "$OUT"
cp "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf" "$OUT/modelo_evaluado.sdf"
sha256sum "$OUT/modelo_evaluado.sdf" > "$OUT/modelo_sha256.txt"
export GZ_PARTITION="kairo_movimientos_$$"
export ROS_DOMAIN_ID="${KAIRO_MOV_DOMAIN:-$((100 + $$ % 100))}"
echo "ROS_DOMAIN_ID=$ROS_DOMAIN_ID GZ_PARTITION=$GZ_PARTITION"
cleanup() {
  if [ ! -f "$OUT/launch.pid" ]; then return; fi
  launch_group="$(cat "$OUT/launch.pid")"
  if [[ ! "$launch_group" =~ ^[0-9]+$ ]]; then return; fi
  kill -INT -- "-$launch_group" 2>/dev/null || true
  sleep 2
  kill -TERM -- "-$launch_group" 2>/dev/null || true
}
setsid -f bash -c 'echo $$ > "$1"; shift; exec "$@"' _ "$OUT/launch.pid" ros2 launch kairo_control kairo.launch.py "proyecto:=$KAIRO_ROOT" headless:=true "salida:=$OUT/simulacion" monitor:=false dqn:=false >"$OUT/launch.log" 2>&1
trap cleanup EXIT
python3 "$KAIRO_ROOT/scripts/medir_movimientos.py" "$OUT" "$@"
echo "Resultados: $OUT"
