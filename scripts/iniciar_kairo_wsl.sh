#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export GZ_SIM_RESOURCE_PATH="$KAIRO_ROOT/modelos:$KAIRO_ROOT/modelos/turtlebot3_simulations/turtlebot3_gazebo/models${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"
case "${1:-sim}" in
  sim) exec gz sim -r -v 3 "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf" ;;
  server) exec gz sim -s -r --headless-rendering -v 3 "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf" ;;
  bridge) exec ros2 run ros_gz_bridge parameter_bridge /world/arena_2x2/control@ros_gz_interfaces/srv/ControlWorld /world/arena_2x2/set_pose/blocking@ros_gz_interfaces/srv/SetEntityPose --ros-args -p "config_file:=$KAIRO_ROOT/scripts/kairo_bridge.yaml" ;;
  episodio)
    export PYTHONPATH="$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
    shift
    exec python3 -m kairo_control.gestor_episodios --salida "$KAIRO_ROOT/resultados/wsl" "$@"
    ;;
  sensores|estado|monitor)
    export PYTHONPATH="$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
    modulo=emulador_sensores
    if [ "$1" = estado ]; then modulo=estado; fi
    if [ "$1" = monitor ]; then modulo=monitor_episodios; fi
    shift
    if [ "$modulo" = monitor_episodios ]; then
      exec python3 -m kairo_control.monitor_episodios --ros-args -p use_sim_time:=true -p "salida:=$KAIRO_ROOT/resultados/wsl" "$@"
    fi
    if [ "$modulo" = estado ]; then
      exec python3 -m kairo_control.estado --ros-args -p use_sim_time:=true -p "escenario:=$KAIRO_ROOT/ros2_ws/src/kairo_control/config/escenario_inicial.json" "$@"
    fi
    exec python3 -m kairo_control.emulador_sensores --ros-args -p use_sim_time:=true "$@"
    ;;
  *) echo "Uso: bash scripts/iniciar_kairo_wsl.sh [sim|server|bridge|sensores|estado|episodio|monitor]" >&2; exit 2 ;;
esac
