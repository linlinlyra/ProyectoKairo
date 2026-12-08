#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$KAIRO_ROOT/entorno_gym:$KAIRO_ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
OUT="$(mktemp -d "$KAIRO_ROOT/resultados/dqn/verificacion_reinicio_$(date +%Y%m%d_%H%M%S)_XXXXXX")"
cp "$KAIRO_ROOT/modelos/dqn/politica.npz" "$OUT/politica_evaluada.npz"
cp "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf" "$OUT/modelo_evaluado.sdf"
cp "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf" "$OUT/mundo_evaluado.sdf"
cp "$KAIRO_ROOT/ros2_ws/src/kairo_control/kairo_control/gestor_episodios.py" "$OUT/gestor_evaluado.py"
sha256sum "$OUT/"*.sdf "$OUT/politica_evaluada.npz" "$OUT/gestor_evaluado.py" >"$OUT/hashes.txt"
export ROS_DOMAIN_ID=99
export GZ_PARTITION="kairo_verificar_reinicio_$$"
cleanup() {
  if [ -f "$OUT/launch.pid" ]; then
    group="$(cat "$OUT/launch.pid")"
    if [[ "$group" =~ ^[0-9]+$ ]]; then
      kill -INT -- "-$group" 2>/dev/null || true
      sleep 2
      kill -TERM -- "-$group" 2>/dev/null || true
    fi
  fi
}
trap cleanup EXIT
echo "Verificación de reinicio: $OUT"
setsid -f bash -c 'echo $$ > "$1"; shift; exec "$@"' _ "$OUT/launch.pid" ros2 launch "$KAIRO_ROOT/ros2_ws/src/kairo_control/launch/kairo.launch.py" "proyecto:=$KAIRO_ROOT" "salida:=$OUT/simulacion" headless:=true dqn:=false monitor:=false fuente_pose:=mundo_idealizado >"$OUT/launch.log" 2>&1
python3 "$KAIRO_ROOT/scripts/verificar_reinicio.py" "$OUT" >"$OUT/ensayos.log" 2>&1
cleanup
trap - EXIT
cmp "$OUT/politica_evaluada.npz" "$KAIRO_ROOT/modelos/dqn/politica.npz"
cmp "$OUT/modelo_evaluado.sdf" "$KAIRO_ROOT/modelos/kairo_burger_wsl/model.sdf"
cmp "$OUT/mundo_evaluado.sdf" "$KAIRO_ROOT/mundos/arena_2x2_wsl.sdf"
cmp "$OUT/gestor_evaluado.py" "$KAIRO_ROOT/ros2_ws/src/kairo_control/kairo_control/gestor_episodios.py"
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/analizar_reinicio.py" "$OUT"
