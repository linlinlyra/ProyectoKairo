#!/usr/bin/env bash
set -eo pipefail
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
KAIRO_GYM_VENV="${KAIRO_GYM_VENV:-$HOME/kairo_gym_venv}"
TEST_ROOT="$(mktemp -d /tmp/kairo-dqn-XXXXXX)"
echo "Resultados de prueba: $TEST_ROOT"
"$KAIRO_GYM_VENV/bin/python" -m unittest discover -s "$KAIRO_ROOT/entorno_gym/tests" -v
"$KAIRO_GYM_VENV/bin/python" -m kairo_gym.train --episodios 5 --validacion-episodios 2 --salida "$TEST_ROOT/train"
"$KAIRO_GYM_VENV/bin/python" -m kairo_gym.train --episodios 6 --validacion-episodios 2 --salida "$TEST_ROOT/train" --reanudar "$TEST_ROOT/train/checkpoint_actual.pt"
