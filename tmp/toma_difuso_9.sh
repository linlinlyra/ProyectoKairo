#!/usr/bin/env bash
set -eo pipefail
for pid in $(pgrep -f '^/usr/bin/python3 /opt/ros/lyrical/bin/ros2 launch /mnt/c/ProyectoKairo/ros2_ws/src/kairo_control/launch/kairo.launch.py .*salida:=/tmp/kairo_demo_difuso_continuo_' || true); do
  kill -TERM -- "-$pid" 2>/dev/null || true
done
sleep 2
KAIRO_REPETIR=true KAIRO_CUENTA_REGRESIVA=20 bash /mnt/c/ProyectoKairo/avance3/demostrar_wsl.sh difuso_continuo 9 2>&1 | tee /mnt/c/ProyectoKairo/tmp/kairo_toma_difuso_9.log
