#!/usr/bin/env bash
set -eo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ ! "${2:-}" =~ ^([1-9]|1[0-9]|20)$ ]]; then
  echo "Uso: bash avance3/demostrar_wsl.sh <método> <episodio 1-20>" >&2
  exit 2
fi
episode="$2"
exchange="$(realpath -m "${KAIRO_ASTAR_INTERCAMBIO:-$ROOT/resultados/avance3/astar}")"
case "$1" in
  astar_perfecto|astar_desactualizado)
    export ROS_DOMAIN_ID=120
    mode="${1#astar_}"
    test -f "$exchange/listo.json"
    test ! -f "$exchange/detener"
    options=(astar:=true "modo_astar:=$mode" "intercambio_astar:=$exchange");;
  difuso_continuo|difuso_discreto)
    export ROS_DOMAIN_ID=121
    options=(difuso:=true "modo_difuso:=${1#difuso_}");;
  dqn)
    export ROS_DOMAIN_ID=122
    options=(dqn:=true);;
  *) echo "Método inválido: $1" >&2; exit 2;;
esac
source "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"
source "${KAIRO_ROS_WS:-$HOME/kairo_ws}/install/setup.bash"
export PYTHONPATH="$ROOT/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
export GZ_PARTITION="kairo_demostracion_${1}_$$"
OUT="$(mktemp -d "${TMPDIR:-/tmp}/kairo_demo_${1}_XXXXXX")"
echo "Método: $1 | Episodio: $episode | Semilla: 4090 | ROS_DOMAIN_ID=$ROS_DOMAIN_ID"
echo "Archivos de la demostración: $OUT"
setsid ros2 launch "$ROOT/ros2_ws/src/kairo_control/launch/kairo.launch.py" \
  "proyecto:=$ROOT" "salida:=$OUT" "headless:=${KAIRO_HEADLESS:-false}" \
  fuente_pose:=mundo_idealizado filtrar_aislados_scan:=true "metodo:=$1" "${options[@]}" &
launch=$!
trap 'kill -INT -- "-$launch" 2>/dev/null || true' EXIT
trap 'exit 130' INT TERM
if [[ "${KAIRO_ESPERAR_ENTER:-false}" == true ]]; then
  printf '\n%s | Episodio %s. Pulsa Enter para iniciar la prueba.\n' "$1" "$episode"
  read -r
elif [[ "${KAIRO_CUENTA_REGRESIVA:-0}" =~ ^([1-9]|[1-5][0-9]|60)$ ]]; then
  printf '\n%s | Episodio %s. Inicio automático en %s segundos.\n' "$1" "$episode" "$KAIRO_CUENTA_REGRESIVA"
  sleep "$KAIRO_CUENTA_REGRESIVA"
fi
while true; do
  python3 -m kairo_control.gestor_episodios --seed 4090 --episodio "$episode" --salida "$OUT"
  if [[ "${KAIRO_REPETIR:-false}" != true ]]; then
    wait "$launch"
    break
  fi
  uid="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["ejecucion_id"])' "$OUT/escenario_actual.json")"
  result="$OUT/evaluaciones/$1/$uid/resultado.json"
  while [[ ! -f "$result" ]]; do
    kill -0 "$launch"
    sleep 1
  done
  printf '\nRecorrido terminado. Pulsa Enter para repetir el episodio %s, o Ctrl+C para cerrar.\n' "$episode"
  read -r
done
