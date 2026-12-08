#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cp -r "$KAIRO_ROOT/ros2_ws/src/kairo_control/." "$HOME/kairo_ws/src/"
cd "$HOME/kairo_ws"
colcon build --packages-select kairo_control
source install/setup.bash
python3 -c 'import inspect; from kairo_control.estado import Estado; assert "0.01" in inspect.getsource(Estado.__init__), "Se cargó una instalación anterior"'
python3 -m unittest discover -s "$KAIRO_ROOT/ros2_ws/src/kairo_control/test" -v
OUT="$KAIRO_ROOT/resultados/dqn/telemetria_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUT"
export GZ_PARTITION="kairo_telemetria_$$"
export ROS_DOMAIN_ID=87
pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill -INT -- "-$pid" 2>/dev/null || true; done
  sleep 2
  for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
setsid python3 "$KAIRO_ROOT/scripts/registrar_transferencia.py" "$OUT/telemetria.jsonl" --ros-args -p use_sim_time:=true >"$OUT/registro.log" 2>&1 &
pids+=("$!")
setsid ros2 launch kairo_control kairo.launch.py "proyecto:=$KAIRO_ROOT" headless:=true "salida:=$OUT/simulacion" dqn:=true metodo:=dqn_prueba >"$OUT/launch.log" 2>&1 &
pids+=("$!")
python3 "$KAIRO_ROOT/scripts/verificar_dqn_entrenado.py" "$OUT/simulacion" "$OUT/resultado.json" 3031
cleanup
trap - EXIT
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/analizar_telemetria.py" "$OUT"
echo "Telemetría: $OUT"
