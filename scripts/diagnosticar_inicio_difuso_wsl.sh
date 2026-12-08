#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
export PYTHONPATH="/mnt/c/ProyectoKairo/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
OUT=/mnt/c/ProyectoKairo/avance2/diagnostico_inicio
mkdir -p "$OUT"
export ROS_DOMAIN_ID=104 GZ_PARTITION="kairo_inicio_$$"
cleanup(){ if [ -f "$OUT/launch.pid" ];then group="$(cat "$OUT/launch.pid")";if [[ "$group" =~ ^[0-9]+$ ]];then kill -INT -- "-$group" 2>/dev/null || true;sleep 2;kill -TERM -- "-$group" 2>/dev/null || true;fi;fi; }
trap cleanup EXIT
setsid -f bash -c 'echo $$ > "$1";shift;exec "$@"' _ "$OUT/launch.pid" ros2 launch /mnt/c/ProyectoKairo/ros2_ws/src/kairo_control/launch/kairo.launch.py proyecto:=/mnt/c/ProyectoKairo "salida:=$OUT/simulacion" headless:=true monitor:=false dqn:=false difuso:=false >"$OUT/launch.log" 2>&1
python3 /mnt/c/ProyectoKairo/scripts/diagnosticar_inicio_difuso.py "$OUT" >"$OUT/ejecucion.log" 2>&1
