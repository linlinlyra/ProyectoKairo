#!/usr/bin/env bash
set -eo pipefail
KAIRO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
KAIRO_GYM_VENV="${KAIRO_GYM_VENV:-$HOME/kairo_gym_venv}"
KAIRO_GYM_SRC="${KAIRO_GYM_SRC:-$HOME/kairo_gym_src}"
mkdir -p "$KAIRO_GYM_SRC"
cp "$KAIRO_ROOT/entorno_gym/pyproject.toml" "$KAIRO_GYM_SRC/"
cp -r "$KAIRO_ROOT/entorno_gym/kairo_gym" "$KAIRO_GYM_SRC/"
if [ ! -x "$KAIRO_GYM_VENV/bin/python" ]; then
  python3 -m venv --without-pip --system-site-packages "$KAIRO_GYM_VENV"
fi
if ! "$KAIRO_GYM_VENV/bin/python" -m pip --version >/dev/null 2>&1; then
  PIP_TMP="$(mktemp -d /tmp/kairo-pip-XXXXXX)"
  curl -fsSL https://bootstrap.pypa.io/pip/pip.pyz -o "$PIP_TMP/pip.pyz"
  python3 "$PIP_TMP/pip.pyz" --python "$KAIRO_GYM_VENV/bin/python" install pip
fi
"$KAIRO_GYM_VENV/bin/python" -m pip install "$KAIRO_GYM_SRC"
"$KAIRO_GYM_VENV/bin/python" -c 'import gymnasium, numpy, kairo_gym; print("Gymnasium", gymnasium.__version__, "NumPy", numpy.__version__)'
echo "Activar con: source $KAIRO_GYM_VENV/bin/activate"
