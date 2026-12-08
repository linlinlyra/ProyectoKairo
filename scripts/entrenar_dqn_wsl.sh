#!/usr/bin/env bash
set -eo pipefail
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
KAIRO_GYM_VENV="${KAIRO_GYM_VENV:-$HOME/kairo_gym_venv}"
exec "$KAIRO_GYM_VENV/bin/python" -m kairo_gym.train \
  --salida "$KAIRO_ROOT/resultados/dqn/entrenamiento_001" \
  --publicar "$KAIRO_ROOT/modelos/dqn/politica.npz" "$@"
