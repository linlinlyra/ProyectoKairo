#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TEST_ROOT="$(mktemp -d /tmp/kairo-estado-XXXXXX)"
export GZ_PARTITION="kairo_estado_$$"
export ROS_DOMAIN_ID=78
export GZ_SIM_RESOURCE_PATH="$KAIRO_ROOT/modelos:$KAIRO_ROOT/modelos/turtlebot3_simulations/turtlebot3_gazebo/models"
echo "Logs y compilación: $TEST_ROOT"
colcon --log-base "$TEST_ROOT/log" build --base-paths "$KAIRO_ROOT/ros2_ws/src" --build-base "$TEST_ROOT/build" --install-base "$TEST_ROOT/install" --packages-select kairo_control
source "$TEST_ROOT/install/setup.bash"
python3 -m unittest discover -s "$KAIRO_ROOT/ros2_ws/src/kairo_control/test" -v
cp "$KAIRO_ROOT/ros2_ws/src/kairo_control/config/escenario_inicial.json" "$TEST_ROOT/escenario.json"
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
setsid ros2 run kairo_control emulador_sensores --ros-args -p use_sim_time:=true >"$TEST_ROOT/sensores.log" 2>&1 &
pids+=("$!")
setsid ros2 run kairo_control estado --ros-args -p use_sim_time:=true -p "escenario:=$TEST_ROOT/escenario.json" >"$TEST_ROOT/estado.log" 2>&1 &
pids+=("$!")
python3 "$KAIRO_ROOT/scripts/verificar_estado_ros.py" "$TEST_ROOT/escenario.json"
