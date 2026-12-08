#!/usr/bin/env bash
set -eo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
bash "$ROOT/scripts/evaluar_difuso_wsl.sh" v1
bash "$ROOT/scripts/evaluar_difuso_wsl.sh" v2
"$HOME/kairo_gym_venv/bin/python" "$ROOT/scripts/analizar_avance2.py" "$ROOT"
