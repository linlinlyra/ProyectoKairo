#!/usr/bin/env bash
set -eo pipefail
OUT="${1:-/mnt/c/ProyectoKairo/resultados/astar/piloto_4070_20261108}"
case "$OUT" in /mnt/c/ProyectoKairo/resultados/astar/*) ;; *) exit 1;; esac
touch "$OUT/detener"
for pid in $(pgrep -f "^python3 /mnt/c/ProyectoKairo/scripts/evaluar_astar.py $OUT perfecto$" || true); do
  kill -INT "$pid" 2>/dev/null || true
done
if [ -f "$OUT/perfecto/launch.pid" ]; then
  group="$(cat "$OUT/perfecto/launch.pid")"
  if [[ "$group" =~ ^[0-9]+$ ]]; then
    kill -INT -- "-$group" 2>/dev/null || true
    sleep 2
    kill -TERM -- "-$group" 2>/dev/null || true
  fi
fi
