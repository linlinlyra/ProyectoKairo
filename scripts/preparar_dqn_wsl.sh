#!/usr/bin/env bash
set -eo pipefail
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
KAIRO_GYM_VENV="${KAIRO_GYM_VENV:-$HOME/kairo_gym_venv}"
bash "$KAIRO_ROOT/scripts/preparar_gym_wsl.sh"
"$KAIRO_GYM_VENV/bin/python" -m pip install 'torch>=2.7,<3' --index-url https://download.pytorch.org/whl/cpu
"$KAIRO_GYM_VENV/bin/python" -m pip install 'matplotlib>=3.7' 'filelock>=3.13'
"$KAIRO_GYM_VENV/bin/python" -c 'import torch; print("PyTorch", torch.__version__, "CUDA", torch.cuda.is_available())'
