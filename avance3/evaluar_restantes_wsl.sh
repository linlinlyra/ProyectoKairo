#!/usr/bin/env bash
set -eo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
for method in astar_perfecto astar_desactualizado difuso_continuo difuso_discreto; do
  bash "$HERE/evaluar_wsl.sh" "$method" "$@"
done
