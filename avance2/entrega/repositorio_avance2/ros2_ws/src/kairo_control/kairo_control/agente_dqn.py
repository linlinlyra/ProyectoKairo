"""Agente greedy a 5 Hz con política NumPy y coordinación de episodios."""
import math
import json
import time

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool, Float64, Float64MultiArray, Int32, String
from std_srvs.srv import Trigger

from .politica_dqn import ACTION_TABLE, NumpyPolicy


class AgenteDQN(Node):
    def __init__(self):
        super().__init__('agente_dqn')
        self.declare_parameter('pesos', '')
        self.declare_parameter('max_edad_estado', .6)
        self.policy = NumpyPolicy(self.get_parameter('pesos').value)
        self.max_age = float(self.get_parameter('max_edad_estado').value)
        if not math.isfinite(self.max_age) or self.max_age <= 0:
            raise ValueError('max_edad_estado debe ser positiva y finita')
        self.active, self.paused = False, False
        self.state, self.state_time, self.cmd = None, None, None
        self.enable_pub = self.create_publisher(Bool, '/model/Kairo/enable', 10)
        self.action_pub = self.create_publisher(Int32, '/kairo/accion_dqn', 10)
        self.latency_pub = self.create_publisher(Float64, '/kairo/tiempo_decision_ms', 10)
        self.trace_pub = self.create_publisher(String, '/kairo/decision_diagnostico', 10)
        self.create_subscription(Float64MultiArray, '/estado_kairo', self.state_cb, 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(Bool, '/kairo/episodio_activo', self.active_cb, latched)
        self.create_service(Trigger, '/kairo/dqn/pausar', self.pause_cb)
        self.timer = self.create_timer(.2, self.watchdog)
        self.get_logger().info(f'Política cargada: {self.policy.path}; episodio de entrenamiento {self.policy.metadata.get("episode")}')

    def state_cb(self, msg):
        if not self.active or self.paused:
            return
        values = list(msg.data)
        if (len(values) != 7 or not all(math.isfinite(v) for v in values) or
                any(v < -1e-6 or v > 1+1e-6 for v in values[:6]) or abs(values[6]) > 1+1e-6):
            self.state = None
            return
        self.state = values
        self.state_time = self.get_clock().now().nanoseconds
        self.decide()

    def watchdog(self):
        if self.cmd is not None and (self.state_time is None or
                (self.get_clock().now().nanoseconds-self.state_time)*1e-9 > self.max_age):
            self.cmd.publish(Twist())

    def stop_commands(self):
        if self.cmd is not None:
            self.cmd.publish(Twist())
            self.destroy_publisher(self.cmd)
            self.cmd = None
        self.state = self.state_time = None

    def active_cb(self, msg):
        previous = self.active
        self.active = msg.data
        if not self.active:
            self.stop_commands()
        elif not previous:
            self.paused = False
            self.state = self.state_time = None

    def pause_cb(self, request, response):
        self.paused = True
        self.stop_commands()
        self.enable_pub.publish(Bool(data=False))
        response.success = True
        response.message = 'DQN suspendido hasta la próxima transición de episodio inactivo a activo'
        return response

    def decide(self):
        if not self.active or self.paused:
            return
        now = self.get_clock().now().nanoseconds
        fresh = (self.state is not None and self.state_time is not None and
                 0 <= (now-self.state_time)*1e-9 <= self.max_age)
        if not fresh:
            if self.cmd is not None:
                self.cmd.publish(Twist())
            return
        if self.cmd is None:
            self.cmd = self.create_publisher(Twist, '/cmd_vel', 10)
        start = time.perf_counter()
        try:
            action = self.policy.act(self.state)
        except ValueError as exc:
            self.cmd.publish(Twist())
            self.state = None
            self.get_logger().error(str(exc))
            return
        duration_ms = (time.perf_counter()-start)*1000
        v, omega = ACTION_TABLE[action]
        command = Twist()
        command.linear.x, command.angular.z = v, omega
        self.cmd.publish(command)
        self.trace_pub.publish(String(data=json.dumps({
            'decision_ns': now, 'publicacion_cmd_ns': self.get_clock().now().nanoseconds,
            'recepcion_estado_ns': self.state_time, 'estado': list(self.state),
            'accion': int(action), 'v': float(v), 'w': float(omega),
            'inferencia_ms': duration_ms})))
        self.action_pub.publish(Int32(data=action))
        self.latency_pub.publish(Float64(data=duration_ms))

    def close(self):
        self.timer.cancel()
        self.stop_commands()
        for _ in range(10):
            self.enable_pub.publish(Bool(data=False))
            time.sleep(.02)


def main(args=None):
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = None
    try:
        node = AgenteDQN()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            if rclpy.ok():
                node.close()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
