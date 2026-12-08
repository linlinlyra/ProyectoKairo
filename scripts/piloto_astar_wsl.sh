#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
OUT="${1:-$KAIRO_ROOT/resultados/astar/piloto_4070_20261108_v2}"
SOURCE="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["fuente_pose"])' "$OUT/protocolo.json")"
MODES="$(python3 -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1])).get("modos_evaluados",["perfecto","desactualizado"])))' "$OUT/protocolo.json")"
case "$SOURCE" in ruedas|mundo_idealizado) ;; *) echo 'Fuente de pose no válida' >&2; exit 1;; esac
cleanup_group() {
  if [ -n "${CURRENT_ROOT:-}" ] && [ -f "$CURRENT_ROOT/launch.pid" ]; then
    group="$(cat "$CURRENT_ROOT/launch.pid")"
    if [[ "$group" =~ ^[0-9]+$ ]]; then
      kill -INT -- "-$group" 2>/dev/null || true
      sleep 2
      kill -TERM -- "-$group" 2>/dev/null || true
    fi
  fi
}
cleanup() { cleanup_group; touch "$OUT/detener"; }
test -f "$OUT/listo.json"
if [ -f "$OUT/detener" ] || [ -f "$OUT/perfecto/resumen.json" ] || [ -f "$OUT/desactualizado/resumen.json" ]; then
  echo 'Usar una salida nueva; no sobrescribir un piloto anterior' >&2
  exit 1
fi
trap cleanup EXIT
for mode in $MODES; do
  CURRENT_ROOT="$OUT/$mode"
  mkdir -p "$CURRENT_ROOT"
  export ROS_DOMAIN_ID=100
  if [ "$mode" = desactualizado ]; then export ROS_DOMAIN_ID=101; fi
  export GZ_PARTITION="kairo_astar_${mode}_$$"
  setsid -f bash -c 'echo $$ > "$1"; shift; exec "$@"' _ "$CURRENT_ROOT/launch.pid" ros2 launch "$KAIRO_ROOT/ros2_ws/src/kairo_control/launch/kairo.launch.py" "proyecto:=$KAIRO_ROOT" "salida:=$CURRENT_ROOT/simulacion" headless:=true dqn:=false astar:=true "modo_astar:=$mode" "metodo:=astar_$mode" "intercambio_astar:=$OUT" "fuente_pose:=$SOURCE" >"$CURRENT_ROOT/launch.log" 2>&1
  python3 "$KAIRO_ROOT/scripts/evaluar_astar.py" "$OUT" "$mode" >"$CURRENT_ROOT/episodios.log" 2>&1
  cleanup_group
done
touch "$OUT/detener"
trap - EXIT
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/informe_astar.py" "$OUT" "$KAIRO_ROOT"
