#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TEST_ROOT="$(mktemp -d /tmp/kairo-politica-entrenada-XXXXXX)"
export GZ_PARTITION="kairo_entrenado_$$"
export ROS_DOMAIN_ID=84
echo "Prueba funcional: $TEST_ROOT"
pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill -INT -- "-$pid" 2>/dev/null || true; done
  sleep 1
  for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
setsid ros2 launch kairo_control kairo.launch.py "proyecto:=$KAIRO_ROOT" headless:=true "salida:=$TEST_ROOT/resultados" dqn:=true "pesos:=$KAIRO_ROOT/modelos/dqn/politica.npz" metodo:=dqn_prueba >"$TEST_ROOT/launch.log" 2>&1 &
pids+=("$!")
python3 "$KAIRO_ROOT/scripts/verificar_dqn_entrenado.py" "$TEST_ROOT/resultados" "$KAIRO_ROOT/resultados/dqn/prueba_funcional_gazebo.json"
