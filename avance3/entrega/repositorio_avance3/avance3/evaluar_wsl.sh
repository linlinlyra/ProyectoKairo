#!/usr/bin/env bash
set -eo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$(realpath -m "${2:-$ROOT/resultados/avance3}")"
seed=4090
episodes=20
case "${1:-}" in
  astar_perfecto) domain=110; options=(astar:=true modo_astar:=perfecto "intercambio_astar:=$OUT/astar");;
  astar_desactualizado) domain=111; options=(astar:=true modo_astar:=desactualizado "intercambio_astar:=$OUT/astar");;
  difuso_continuo) domain=112; options=(difuso:=true modo_difuso:=continuo);;
  difuso_discreto) domain=113; options=(difuso:=true modo_difuso:=discreto);;
  dqn) domain=114; options=(dqn:=true "pesos:=$ROOT/modelos/dqn/politica.npz");;
  *) echo "Selecciona astar_perfecto, astar_desactualizado, difuso_continuo, difuso_discreto o dqn" >&2; exit 2;;
esac
method="$1"
source "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"
source "${KAIRO_ROS_WS:-$HOME/kairo_ws}/install/setup.bash"
export PYTHONPATH="$ROOT/ros2_ws/src/kairo_control:$ROOT/entorno_gym${PYTHONPATH:+:$PYTHONPATH}"
export ROS_DOMAIN_ID="$domain"
export GZ_PARTITION="kairo_avance3_${method}_$$"
folder="$OUT/$method"
mkdir -p "$folder"
exec 9>"$folder/.lote.lock"
flock -n 9
if [[ "$method" == astar_* ]]; then
  test -f "$OUT/astar/listo.json"
  test ! -f "$OUT/astar/detener"
fi
python3 "$ROOT/avance3/evaluar.py" "$ROOT" "$OUT" "$method" "$seed" "$episodes" --preparar
if [[ "$method" == dqn ]]; then
  "$HOME/kairo_gym_venv/bin/python" -m kairo_gym.evaluate "$ROOT/modelos/dqn/politica.npz" \
    --seed "$seed" --episodios "$episodes" --salida "$folder/gym.json" >"$folder/gym.log"
fi
setsid ros2 launch "$ROOT/ros2_ws/src/kairo_control/launch/kairo.launch.py" \
  "proyecto:=$ROOT" "salida:=$folder/simulacion" "headless:=${KAIRO_HEADLESS:-true}" \
  fuente_pose:=mundo_idealizado filtrar_aislados_scan:=true "metodo:=$method" "${options[@]}" \
  9>&- >>"$folder/launch.log" 2>&1 &
launch=$!
cleanup() {
  kill -INT -- "-$launch" 2>/dev/null || true
  for _ in {1..10}; do
    kill -0 -- "-$launch" 2>/dev/null || break
    sleep 1
  done
  kill -TERM -- "-$launch" 2>/dev/null || true
  wait "$launch" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM
python3 -u "$ROOT/avance3/evaluar.py" "$ROOT" "$OUT" "$method" "$seed" "$episodes" | tee -a "$folder/lote.log"
