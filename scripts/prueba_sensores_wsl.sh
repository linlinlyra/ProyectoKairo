#!/usr/bin/env bash
# Prueba aislada. Solo detiene los procesos iniciados por este script.
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TEST_ROOT="$(mktemp -d /tmp/kairo-sensores-XXXXXX)"
export GZ_PARTITION="kairo_sensores_$$"
export ROS_DOMAIN_ID=77
export GZ_SIM_RESOURCE_PATH="$KAIRO_ROOT/modelos:$KAIRO_ROOT/modelos/turtlebot3_simulations/turtlebot3_gazebo/models"
echo "Logs y compilación: $TEST_ROOT"
if command -v colcon >/dev/null; then
  colcon --log-base "$TEST_ROOT/log" build --base-paths "$KAIRO_ROOT/ros2_ws/src" --build-base "$TEST_ROOT/build" --install-base "$TEST_ROOT/install" --packages-select kairo_control
  source "$TEST_ROOT/install/setup.bash"
else
  echo "colcon no instalado: verificando el nodo directamente desde el código."
  export PYTHONPATH="$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
fi
pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill -INT -- "-$pid" 2>/dev/null || true; done
  sleep 1
  for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
setsid gz sim -s -r --headless-rendering "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf" >"$TEST_ROOT/gazebo.log" 2>&1 &
pids+=("$!")
setsid ros2 run ros_gz_bridge parameter_bridge --ros-args -p "config_file:=$KAIRO_ROOT/scripts/kairo_bridge.yaml" >"$TEST_ROOT/bridge.log" 2>&1 &
pids+=("$!")
setsid python3 -m kairo_control.emulador_sensores --ros-args -p use_sim_time:=true -p sigma:=0.0 >"$TEST_ROOT/sensores.log" 2>&1 &
pids+=("$!")
python3 "$KAIRO_ROOT/scripts/verificar_rangos_ros.py"
