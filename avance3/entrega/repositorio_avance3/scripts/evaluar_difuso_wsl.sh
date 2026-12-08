#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/ros2_ws/src/kairo_control:$KAIRO_ROOT/entorno_gym${PYTHONPATH:+:$PYTHONPATH}"
VERSION="${1:-v1}"
case "$VERSION" in v1|v2) ;; *) exit 1;; esac
OUT="${2:-$KAIRO_ROOT/avance2/evaluacion/${VERSION}_validado}"
mkdir -p "$OUT"
python3 "$KAIRO_ROOT/scripts/preparar_avance2_casos.py"
"$HOME/kairo_gym_venv/bin/python" -c 'import json,sys; assert json.load(open(sys.argv[1]))["cumple"]' "$KAIRO_ROOT/avance2/diseno/verificacion_$VERSION.json"
if [ -f "$OUT/politica.json" ]; then
  cmp "$OUT/politica.json" "$KAIRO_ROOT/ros2_ws/src/kairo_control/config/difuso_$VERSION.json"
else
  cp "$KAIRO_ROOT/ros2_ws/src/kairo_control/config/difuso_$VERSION.json" "$OUT/politica.json"
  cp "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf" "$OUT/modelo_evaluado.sdf"
  cp "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf" "$OUT/mundo_evaluado.sdf"
  cp "$KAIRO_ROOT/avance2/evaluacion/casos.json" "$OUT/casos.json"
  cp "$KAIRO_ROOT/ros2_ws/src/kairo_control/kairo_control/politica_difusa.py" "$OUT/politica_evaluada.py"
  cp "$KAIRO_ROOT/ros2_ws/src/kairo_control/kairo_control/monitor_episodios.py" "$OUT/monitor_evaluado.py"
fi
cmp "$OUT/modelo_evaluado.sdf" "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf"
cmp "$OUT/casos.json" "$KAIRO_ROOT/avance2/evaluacion/casos.json"
export ROS_DOMAIN_ID=102
if [ "$VERSION" = v2 ]; then export ROS_DOMAIN_ID=103; fi
export GZ_PARTITION="kairo_difuso_${VERSION}_$$"
cleanup() {
  if [ -f "$OUT/launch.pid" ]; then
    group="$(cat "$OUT/launch.pid")"
    if [[ "$group" =~ ^[0-9]+$ ]]; then
      kill -INT -- "-$group" 2>/dev/null || true; sleep 2; kill -TERM -- "-$group" 2>/dev/null || true
    fi
  fi
}
trap cleanup EXIT
setsid -f bash -c 'echo $$ > "$1"; shift; exec "$@"' _ "$OUT/launch.pid" ros2 launch "$KAIRO_ROOT/ros2_ws/src/kairo_control/launch/kairo.launch.py" "proyecto:=$KAIRO_ROOT" "salida:=$OUT/simulacion" headless:=true dqn:=false astar:=false difuso:=true "config_difuso:=$OUT/politica.json" "metodo:=difuso_$VERSION" fuente_pose:=mundo_idealizado filtrar_aislados_scan:=true >"$OUT/launch.log" 2>&1
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/evaluar_difuso_avance2.py" "$OUT" "$OUT/casos.json" "$VERSION" >"$OUT/ejecucion.log" 2>&1
cmp "$OUT/politica_evaluada.py" "$KAIRO_ROOT/ros2_ws/src/kairo_control/kairo_control/politica_difusa.py"
