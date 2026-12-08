#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/entorno_gym:$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
OUT="${1:-$(mktemp -d "$KAIRO_ROOT/resultados/dqn/comparacion_politicas_4080_$(date +%Y%m%d_%H%M%S)_XXXXXX")}"
PILOT="$KAIRO_ROOT/resultados/dqn/ajuste_gazebo_20261108_111624_n1cw1B"
mkdir -p "$OUT"
echo "Comparación: $OUT"
if [ ! -f "$OUT/protocolo.json" ]; then
  mkdir -p "$OUT/original" "$OUT/candidata"
  cp "$PILOT/politica_inicial.npz" "$OUT/original/politica_evaluada.npz"
  cp "$PILOT/politica_fin_piloto.npz" "$OUT/candidata/politica_evaluada.npz"
  cp "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf" "$OUT/modelo_evaluado.sdf"
  cp "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf" "$OUT/mundo_evaluado.sdf"
fi
python3 "$KAIRO_ROOT/scripts/preparar_comparacion_politicas.py" "$OUT" "$KAIRO_ROOT" >"$OUT/verificacion_protocolo.log"
"$HOME/kairo_gym_venv/bin/python" -m unittest discover -s "$KAIRO_ROOT/scripts" -p test_comparacion_politicas.py -v
python3 -m unittest discover -s "$KAIRO_ROOT/tests" -p test_evaluacion_lotes.py -v
cleanup() {
  if [ -z "${CURRENT_ROOT:-}" ] || [ ! -f "$CURRENT_ROOT/launch.pid" ]; then return; fi
  group="$(cat "$CURRENT_ROOT/launch.pid")"
  if [[ ! "$group" =~ ^[0-9]+$ ]]; then return; fi
  kill -INT -- "-$group" 2>/dev/null || true
  sleep 2
  kill -TERM -- "-$group" 2>/dev/null || true
}
trap cleanup EXIT
for role in original candidata; do
  CURRENT_ROOT="$OUT/$role"
  cmp "$OUT/modelo_evaluado.sdf" "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf"
  cmp "$OUT/mundo_evaluado.sdf" "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf"
  if [ -f "$CURRENT_ROOT/progreso.json" ] && python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))["estado"]=="completo" else 1)' "$CURRENT_ROOT/progreso.json"; then
    echo "Lote $role ya completo; se conserva"
    continue
  fi
  if [ ! -f "$CURRENT_ROOT/evaluacion_gym.json" ]; then
    "$HOME/kairo_gym_venv/bin/python" -m kairo_gym.evaluate "$CURRENT_ROOT/politica_evaluada.npz" --episodios 20 --seed 4080 --salida "$CURRENT_ROOT/evaluacion_gym.json" >"$CURRENT_ROOT/evaluacion_gym.log"
  fi
  export ROS_DOMAIN_ID=94
  if [ "$role" = candidata ]; then export ROS_DOMAIN_ID=95; fi
  export GZ_PARTITION="kairo_comparacion_${role}_$$"
  echo "Iniciando $role: 20 episodios nuevos, epsilon 0"
  setsid -f bash -c 'echo $$ > "$1"; shift; exec "$@"' _ "$CURRENT_ROOT/launch.pid" ros2 launch kairo_control kairo.launch.py "proyecto:=$KAIRO_ROOT" "salida:=$CURRENT_ROOT/simulacion" headless:=true dqn:=true metodo:=dqn "pesos:=$CURRENT_ROOT/politica_evaluada.npz" >"$CURRENT_ROOT/launch.log" 2>&1
  python3 "$KAIRO_ROOT/scripts/evaluar_dqn_gazebo.py" --salida "$CURRENT_ROOT" --pesos "$CURRENT_ROOT/politica_evaluada.npz" --seed 4080 --episodios 20 >"$CURRENT_ROOT/lote.log" 2>&1
  cleanup
  echo "Completado lote $role"
done
trap - EXIT
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/informe_comparacion_politicas.py" "$OUT"
