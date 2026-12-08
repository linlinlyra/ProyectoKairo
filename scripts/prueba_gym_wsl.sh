#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
KAIRO_GYM_VENV="${KAIRO_GYM_VENV:-$HOME/kairo_gym_venv}"
TEST_ROOT="$(mktemp -d /tmp/kairo-gym-XXXXXX)"
export GZ_PARTITION="kairo_gym_$$"
export ROS_DOMAIN_ID=81
echo "Logs y compilación: $TEST_ROOT"
"$KAIRO_GYM_VENV/bin/python" -m unittest discover -s "$KAIRO_ROOT/entorno_gym/tests" -v
"$KAIRO_GYM_VENV/bin/python" -m kairo_gym.demo --episodios 20 --seed 42 --salida "$KAIRO_ROOT/resultados/gym_prueba_aleatoria.json"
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
setsid ros2 launch kairo_control kairo.launch.py "proyecto:=$KAIRO_ROOT" headless:=true "salida:=$TEST_ROOT/resultados" monitor:=false sigma_dist:=0.0 sigma_pos:=0.0 sigma_yaw:=0.0 >"$TEST_ROOT/launch.log" 2>&1 &
pids+=("$!")
"$KAIRO_GYM_VENV/bin/python" "$KAIRO_ROOT/scripts/comparar_gazebo_gym.py" "$TEST_ROOT/resultados" "$KAIRO_ROOT/resultados/comparacion_gazebo_gym.json"
