"""Protocolo ROS del agente con reloj y estados controlados."""
import json
from pathlib import Path
import sys
import time

import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rosgraph_msgs.msg import Clock
from std_msgs.msg import Bool, Float64, Float64MultiArray, Int32
from std_srvs.srv import Trigger

from kairo_control.agente_dqn import AgenteDQN
from kairo_control.politica_dqn import ACTION_TABLE, SHAPES, STATE_ORDER


def constant_policy(path):
    arrays = {name: np.zeros(shape, dtype=np.float32) for name, shape in SHAPES.items()}
    arrays['b3'][0] = 1.
    meta = {'format_version': 1, 'architecture': [7, 64, 64, 5], 'state_order': STATE_ORDER,
            'actions': ACTION_TABLE, 'dt': .2, 'episode': 0, 'uso': 'prueba_del_protocolo'}
    np.savez_compressed(path, **arrays, metadata=np.array(json.dumps(meta)))


def main():
    path = Path(sys.argv[1])
    constant_policy(path)
    rclpy.init(args=['--ros-args', '-p', f'pesos:={path}', '-p', 'use_sim_time:=true'])
    agent = AgenteDQN()
    harness = Node('prueba_agente_dqn')
    executor = SingleThreadedExecutor()
    executor.add_node(agent)
    executor.add_node(harness)
    active = harness.create_publisher(Bool, '/kairo/episodio_activo',
                                      QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    states = harness.create_publisher(Float64MultiArray, '/estado_kairo', 10)
    clock = harness.create_publisher(Clock, '/clock', 10)
    commands, actions, times = [], [], []
    harness.create_subscription(Twist, '/cmd_vel', lambda m: commands.append((m.linear.x, m.angular.z)), 10)
    harness.create_subscription(Int32, '/kairo/accion_dqn', lambda m: actions.append(m.data), 10)
    harness.create_subscription(Float64, '/kairo/tiempo_decision_ms', lambda m: times.append(m.data), 10)
    pause = harness.create_client(Trigger, '/kairo/dqn/pausar')
    sim_ns = 1_000_000_000

    def spin(seconds=.1):
        until = time.monotonic()+seconds
        while time.monotonic() < until:
            executor.spin_once(timeout_sec=.005)

    def step(state=True, invalid=False):
        nonlocal sim_ns
        sim_ns += 200_000_000
        msg = Clock()
        msg.clock.sec, msg.clock.nanosec = divmod(sim_ns, 1_000_000_000)
        clock.publish(msg)
        spin(.04)
        if state:
            states.publish(Float64MultiArray(data=[float('nan')]*7 if invalid else [.5]*7))
        spin(.08)

    try:
        spin(.4)
        for _ in range(3):
            step()
        assert not commands
        active.publish(Bool(data=True))
        spin()
        for _ in range(5):
            step()
        assert (.15, 0.) in commands and actions and set(actions) == {0}
        step(invalid=True)
        step(state=False)
        assert commands[-1] == (0., 0.)
        for _ in range(3):
            step()
        for _ in range(5):
            step(state=False)
        assert commands[-1] == (0., 0.)
        assert pause.wait_for_service(timeout_sec=2)
        future = pause.call_async(Trigger.Request())
        until = time.monotonic()+3
        while not future.done() and time.monotonic() < until:
            spin(.02)
        assert future.done() and future.result().success
        spin(.3)
        assert harness.count_publishers('/cmd_vel') == 0
        count = len(actions)
        for _ in range(3):
            step()
        assert len(actions) == count
        active.publish(Bool(data=False))
        spin()
        active.publish(Bool(data=True))
        spin()
        for _ in range(5):
            step()
        assert len(actions) > count
        assert times and all(np.isfinite(t) and t >= 0 for t in times)
        active.publish(Bool(data=False))
        spin(.2)
        assert harness.count_publishers('/cmd_vel') == 0
        print(json.dumps({'activacion': True, 'estado_invalido': True, 'estado_antiguo': True,
                          'pausa_y_reinicio': True, 'acciones': len(actions),
                          'latencia_media_ms': float(np.mean(times))}, indent=2), flush=True)
    finally:
        agent.close()
        executor.shutdown()
        agent.destroy_node()
        harness.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
