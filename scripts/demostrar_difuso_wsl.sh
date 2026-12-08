#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT/ros2_ws/src/kairo_control:$ROOT/entorno_gym${PYTHONPATH:+:$PYTHONPATH}"
CASE="${1:-obstaculo_frontal}"
mkdir -p "$ROOT/avance2/demos"
OUT="$(mktemp -d "$ROOT/avance2/demos/demo_XXXXXX")"
export ROS_DOMAIN_ID=106 GZ_PARTITION="kairo_demo_difuso_$$"
cleanup(){ if [ -f "$OUT/launch.pid" ];then group="$(cat "$OUT/launch.pid")";if [[ "$group" =~ ^[0-9]+$ ]];then kill -INT -- "-$group" 2>/dev/null || true;sleep 2;kill -TERM -- "-$group" 2>/dev/null || true;fi;fi; }
trap cleanup EXIT
setsid -f bash -c 'echo $$ > "$1";shift;exec "$@"' _ "$OUT/launch.pid" ros2 launch "$ROOT/ros2_ws/src/kairo_control/launch/kairo.launch.py" "proyecto:=$ROOT" "salida:=$OUT/simulacion" headless:=false difuso:=true "config_difuso:=$ROOT/ros2_ws/src/kairo_control/config/difuso_v2.json" metodo:=difuso_demo fuente_pose:=mundo_idealizado filtrar_aislados_scan:=true >"$OUT/launch.log" 2>&1
python3 "$ROOT/scripts/ejecutar_demo_difuso.py" "$ROOT" "$OUT" "$CASE"
echo "Demostración finalizada. Datos en $OUT. Cierra con Ctrl+C."
while kill -0 "$(cat "$OUT/launch.pid")" 2>/dev/null; do sleep 1; done
