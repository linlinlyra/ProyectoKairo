#!/usr/bin/env bash
set -eo pipefail
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${KAIRO_REPET_OUT:-$(mktemp -d "$KAIRO_ROOT/resultados/dqn/repeticiones_giros_$(date +%Y%m%d_%H%M%S)_XXXXXX")}"
echo "Lote: $OUT"
for repeat in 1 2 3; do
  if [ -f "$OUT/repeticion_$repeat/resumen.json" ]; then
    python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert len(r)==2 and {x["ensayo"] for x in r}=={"cerrado_izquierda","cerrado_derecha"}' "$OUT/repeticion_$repeat/resumen.json"
    echo "Conservada repetición completa $repeat/3"
    continue
  fi
  options=(--cerrados)
  if [ "$repeat" = 2 ]; then options+=(--invertir); fi
  echo "Iniciando repetición $repeat/3"
  KAIRO_MOV_DOMAIN="$((150 + repeat))" KAIRO_MOV_OUT="$OUT/repeticion_$repeat" bash "$KAIRO_ROOT/scripts/medir_movimientos_wsl.sh" "${options[@]}" >"$OUT/repeticion_$repeat.log" 2>&1
  echo "Completada repetición $repeat/3"
done
"$HOME/kairo_gym_venv/bin/python" "$KAIRO_ROOT/scripts/ajustar_respuesta_angular.py" "$OUT"
echo "Resultados: $OUT"
