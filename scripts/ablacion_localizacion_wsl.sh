#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/entorno_gym:$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
OUT="${1:-$(mktemp -d "$KAIRO_ROOT/resultados/dqn/ablacion_localizacion_$(date +%Y%m%d_%H%M%S)_XXXXXX")}"
mkdir -p "$OUT"
echo "Ablación: $OUT"
python3 "$KAIRO_ROOT/scripts/ablacion_localizacion.py" preparar "$OUT" "$KAIRO_ROOT"
cleanup() {
  for pidfile in launch.pid deriva.pid; do
    if [ -n "${CURRENT_ROOT:-}" ] && [ -f "$CURRENT_ROOT/$pidfile" ]; then
      group="$(cat "$CURRENT_ROOT/$pidfile")"
      if [[ "$group" =~ ^[0-9]+$ ]]; then
        kill -INT -- "-$group" 2>/dev/null || true
        sleep 2
        kill -TERM -- "-$group" 2>/dev/null || true
      fi
    fi
  done
}
trap cleanup EXIT
for role in ruedas mundo_idealizado; do
  CURRENT_ROOT="$OUT/$role"
  if [ -f "$CURRENT_ROOT/progreso.json" ] && python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))["estado"]=="completo" else 1)' "$CURRENT_ROOT/progreso.json"; then
    continue
  fi
  "$HOME/kairo_gym_venv/bin/python" -m kairo_gym.evaluate "$CURRENT_ROOT/politica_evaluada.npz" --episodios 3 --seed 4070 --salida "$CURRENT_ROOT/evaluacion_gym.json" >"$CURRENT_ROOT/evaluacion_gym.log"
  export ROS_DOMAIN_ID=96
  if [ "$role" = mundo_idealizado ]; then export ROS_DOMAIN_ID=97; fi
  export GZ_PARTITION="kairo_localizacion_${role}_$$"
  setsid -f bash -c 'echo $$ > "$1"; shift; exec "$@"' _ "$CURRENT_ROOT/launch.pid" ros2 launch "$KAIRO_ROOT/ros2_ws/src/kairo_control/launch/kairo.launch.py" "proyecto:=$KAIRO_ROOT" "salida:=$CURRENT_ROOT/simulacion" headless:=true dqn:=true metodo:=dqn "fuente_pose:=$role" "pesos:=$CURRENT_ROOT/politica_evaluada.npz" >"$CURRENT_ROOT/launch.log" 2>&1
  setsid -f bash -c 'echo $$ > "$1"; shift; exec "$@"' _ "$CURRENT_ROOT/deriva.pid" python3 "$KAIRO_ROOT/scripts/registrar_deriva.py" "$CURRENT_ROOT" >"$CURRENT_ROOT/deriva.log" 2>&1
  python3 "$KAIRO_ROOT/scripts/evaluar_dqn_gazebo.py" --salida "$CURRENT_ROOT" --pesos "$CURRENT_ROOT/politica_evaluada.npz" --seed 4070 --episodios 3 >"$CURRENT_ROOT/lote.log" 2>&1
  cleanup
  echo "Completado: $role"
done
trap - EXIT
python3 "$KAIRO_ROOT/scripts/ablacion_localizacion.py" informe "$OUT" "$KAIRO_ROOT"
