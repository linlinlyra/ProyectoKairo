#!/usr/bin/env bash
set -eo pipefail
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$KAIRO_ROOT/resultados/dqn/continuacion_validada_20_20261108"
bash "$KAIRO_ROOT/scripts/entrenar_validado_gazebo_wsl.sh" "$OUT" 20
bash "$KAIRO_ROOT/scripts/verificar_ajuste_validado_wsl.sh" "$OUT" 20
