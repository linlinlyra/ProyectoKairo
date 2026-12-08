#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$(mktemp -d "$KAIRO_ROOT/resultados/dqn/rangos_angulares_$(date +%Y%m%d_%H%M%S)_XXXXXX")"
echo "Lote: $OUT"
"$HOME/kairo_gym_venv/bin/python" -m unittest discover -s "$KAIRO_ROOT/scripts" -p test_rangos_angulares.py -v
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/ajustar_rangos_angulares.py" "$OUT" >"$OUT/ajuste.log"
cp "$KAIRO_ROOT/scripts/protocolo_validacion_rangos.json" "$OUT/protocolo.json"
cp "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf" "$OUT/modelo_evaluado.sdf"
export ROS_DOMAIN_ID=190
export GZ_PARTITION="kairo_rangos_$$"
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
python3 "$KAIRO_ROOT/scripts/medir_transiciones.py" "$OUT" "$OUT/protocolo.json"
cleanup
trap - EXIT
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/validar_rangos_angulares.py" "$OUT"
