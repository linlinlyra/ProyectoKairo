#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BATCH_ROOT="${1:-$KAIRO_ROOT/resultados/dqn/evaluacion_gazebo_2027_001}"
KAIRO_GYM_VENV="${KAIRO_GYM_VENV:-$HOME/kairo_gym_venv}"
export GZ_PARTITION="kairo_lote_dqn_$$"
export ROS_DOMAIN_ID="${KAIRO_EVAL_DOMAIN:-86}"
mkdir -p "$BATCH_ROOT"
if [ ! -f "$BATCH_ROOT/politica_evaluada.npz" ]; then
  cp "$KAIRO_ROOT/modelos/dqn/politica.npz" "$BATCH_ROOT/politica_evaluada.npz"
fi
python3 -m unittest discover -s "$KAIRO_ROOT/tests" -p test_evaluacion_lotes.py -v
if [ ! -f "$BATCH_ROOT/evaluacion_gym.json" ]; then
  "$KAIRO_GYM_VENV/bin/python" -m kairo_gym.evaluate "$BATCH_ROOT/politica_evaluada.npz" --episodios 20 --seed 2027 --salida "$BATCH_ROOT/evaluacion_gym.json" >"$BATCH_ROOT/evaluacion_gym.log"
fi
pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill -INT -- "-$pid" 2>/dev/null || true; done
  for attempt in {1..20}; do
    alive=false
    for pid in "${pids[@]}"; do if kill -0 "$pid" 2>/dev/null; then alive=true; fi; done
    if [ "$alive" = false ]; then break; fi
    sleep .25
  done
  for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
setsid ros2 launch kairo_control kairo.launch.py "proyecto:=$KAIRO_ROOT" headless:=true "salida:=$BATCH_ROOT/simulacion" dqn:=true "pesos:=$BATCH_ROOT/politica_evaluada.npz" metodo:=dqn >"$BATCH_ROOT/launch.log" 2>&1 &
pids+=("$!")
python3 "$KAIRO_ROOT/scripts/evaluar_dqn_gazebo.py" --salida "$BATCH_ROOT" --pesos "$BATCH_ROOT/politica_evaluada.npz" --seed 2027 --episodios 20
"$KAIRO_GYM_VENV/bin/python" "$KAIRO_ROOT/scripts/informe_lote_dqn.py" "$BATCH_ROOT"
