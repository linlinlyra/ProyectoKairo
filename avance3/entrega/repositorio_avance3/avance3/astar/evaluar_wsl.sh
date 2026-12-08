#!/usr/bin/env bash
set -eo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
bash "$HERE/../evaluar_wsl.sh" astar_perfecto "$@"
bash "$HERE/../evaluar_wsl.sh" astar_desactualizado "$@"
