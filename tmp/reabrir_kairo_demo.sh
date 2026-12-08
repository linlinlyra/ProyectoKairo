#!/usr/bin/env bash
set -eo pipefail
for pid in 479 1633 1634 2231; do
  if [[ -r "/proc/$pid/cmdline" ]] && tr '\0' ' ' <"/proc/$pid/cmdline" | grep -Eq 'ros2 launch /mnt/c/ProyectoKairo/.*salida:=/tmp/kairo_demo_'; then
    kill -TERM -- "-$pid" 2>/dev/null || true
  fi
done
sleep 2
export KAIRO_REPETIR=true
bash /mnt/c/ProyectoKairo/avance3/demostrar_wsl.sh dqn 3 2>&1 | tee /mnt/c/ProyectoKairo/tmp/kairo_grabacion_dqn.log
