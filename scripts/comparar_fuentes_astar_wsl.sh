#!/usr/bin/env bash
set -eo pipefail
"$HOME/kairo_gym_venv/bin/python" /mnt/c/ProyectoKairo/scripts/comparar_fuentes_astar.py \
  /mnt/c/ProyectoKairo/resultados/astar/piloto_4070_20261108_v2 \
  /mnt/c/ProyectoKairo/resultados/astar/idealizado_4070_20261108_v2 /mnt/c/ProyectoKairo
