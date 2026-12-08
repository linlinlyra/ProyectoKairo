#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/lyrical/setup.bash
source "$HOME/kairo_ws/install/setup.bash"
export ROS_DOMAIN_ID=122
export PYTHONPATH="/mnt/c/ProyectoKairo/ros2_ws/src/kairo_control${PYTHONPATH:+:$PYTHONPATH}"
python3 -m kairo_control.gestor_episodios --seed 4090 --episodio 3 --salida /tmp/kairo_demo_dqn_QTP0rb
