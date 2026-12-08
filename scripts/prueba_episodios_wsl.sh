#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TEST_ROOT="$(mktemp -d /tmp/kairo-episodios-XXXXXX)"
export GZ_PARTITION="kairo_episodios_$$"
export ROS_DOMAIN_ID=79
export GZ_SIM_RESOURCE_PATH="$KAIRO_ROOT/modelos:$KAIRO_ROOT/modelos/turtlebot3_simulations/turtlebot3_gazebo/models"
echo "Logs y compilación: $TEST_ROOT"
colcon --log-base "$TEST_ROOT/log" build --base-paths "$KAIRO_ROOT/ros2_ws/src" --build-base "$TEST_ROOT/build" --install-base "$TEST_ROOT/install" --packages-select kairo_control
source "$TEST_ROOT/install/setup.bash"
python3 -m unittest discover -s "$KAIRO_ROOT/ros2_ws/src/kairo_control/test" -v
pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill -INT -- "-$pid" 2>/dev/null || true; done
  sleep 1
  for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
setsid ros2 launch kairo_control kairo.launch.py "proyecto:=$KAIRO_ROOT" headless:=true "salida:=$TEST_ROOT/resultados" >"$TEST_ROOT/launch.log" 2>&1 &
pids+=("$!")
python3 "$KAIRO_ROOT/scripts/verificar_episodios_ros.py" "$TEST_ROOT/resultados"
