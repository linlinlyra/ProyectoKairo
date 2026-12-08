"""Seguidor ROS con plannerAStarGrid/controllerPurePursuit en MATLAB vía JSON."""
import json
import math
from pathlib import Path
import time
from uuid import uuid4

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool, Float64, String
from std_srvs.srv import Trigger
from .gestor_episodios import guardar_json


def validar_respuesta(response, request):
    if response['id'] != request['id'] or response['ejecucion_id'] != request['ejecucion_id']:
        raise ValueError('La respuesta MATLAB pertenece a otra solicitud o episodio')
    v, w, duration = (response[k] for k in ('v', 'w', 'tiempo_control_ms'))
    if (not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                for x in (v, w, duration)) or not 0 <= v <= .15 or abs(w) > 1.2+1e-9 or duration < 0):
        raise ValueError('Respuesta MATLAB inválida o fuera de límites')
    return float(v), float(w), float(duration)


class AgenteAStar(Node):
    def __init__(self):
        super().__init__('agente_astar')
        for name, default in [('escenario', ''), ('intercambio', ''), ('modo', 'perfecto')]:
            self.declare_parameter(name, default)
        self.scene = Path(self.get_parameter('escenario').value)
        self.root = Path(self.get_parameter('intercambio').value)
        self.mode = self.get_parameter('modo').value
        if self.mode not in ('perfecto', 'desactualizado') or not (self.root/'listo.json').exists():
            raise ValueError('Falta servicio MATLAB listo o modo válido')
        self.active, self.paused = False, False
        self.latest = self.pending = self.cmd = None
        self.last_scan = None
        self.last_cmd_ns = None
        self.trace = (self.root/f'acciones_{self.mode}.jsonl').open('a', buffering=1)
        self.enable = self.create_publisher(Bool, '/model/Kairo/enable', 10)
        self.latency = self.create_publisher(Float64, '/kairo/tiempo_decision_ms', 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(Bool, '/kairo/episodio_activo', self.active_cb, latched)
        self.create_subscription(String, '/kairo/estado_diagnostico', self.state_cb, 10)
        self.create_service(Trigger, '/kairo/astar/pausar', self.pause_cb)
        self.create_timer(.01, self.tick)

    def stop(self):
        if self.cmd is not None:
            self.cmd.publish(Twist())
            self.destroy_publisher(self.cmd)
            self.cmd = None
        self.pending = self.latest = None
        self.last_scan = self.last_cmd_ns = None

    def active_cb(self, msg):
        previous = self.active
        self.active = msg.data
        if not self.active:
            self.stop()
        elif not previous:
            self.paused = False
            self.latest = None

    def pause_cb(self, request, response):
        self.paused = True
        self.stop()
        self.enable.publish(Bool(data=False))
        response.success = True
        response.message = 'A* pausado y publicador cmd_vel liberado'
        return response

    def state_cb(self, msg):
        if self.active and not self.paused:
            self.latest = json.loads(msg.data)

    def tick(self):
        if not self.active or self.paused:
            return
        now = self.get_clock().now().nanoseconds
        if self.cmd is not None and self.last_cmd_ns is not None and now-self.last_cmd_ns > 600_000_000:
            self.cmd.publish(Twist())
        if self.pending is not None:
            request, started = self.pending
            try:
                response = json.loads((self.root/'respuestas'/f"{request['id']}.json").read_text())
            except (OSError, ValueError):
                response = None
            if response is not None and response.get('id') == request['id']:
                v, w, duration = validar_respuesta(response, request)
                age = (now-request['scan_ns'])*1e-9
                if 0 <= age <= .6:
                    if self.cmd is None:
                        self.cmd = self.create_publisher(Twist, '/cmd_vel', 10)
                    cmd = Twist()
                    cmd.linear.x, cmd.angular.z = v, w
                    self.cmd.publish(cmd)
                    self.last_cmd_ns = now
                    self.latency.publish(Float64(data=duration))
                    self.trace.write(json.dumps({**request, **response, 'publicacion_cmd_ns': now,
                        'edad_scan_al_mandar_s': age, 'transporte_y_calculo_wall_ms': (time.perf_counter()-started)*1000})+'\n')
                self.pending = None
            elif time.perf_counter()-started > 2:
                if self.cmd is not None:
                    self.cmd.publish(Twist())
                self.get_logger().error('MATLAB no respondió dentro de 2 s; orden cero')
                with (self.root/f'incidencias_{self.mode}.jsonl').open('a') as stream:
                    stream.write(json.dumps({'ejecucion_id': request['ejecucion_id'],
                        'solicitud_id': request['id'], 'error': 'timeout_matlab', 'sim_ns': now})+'\n')
                self.pending = None
            return
        if self.latest is None or self.latest['scan_ns'] == self.last_scan:
            return
        state = self.latest
        age = (now-state['scan_ns'])*1e-9
        if not 0 <= age <= .6:
            return
        try:
            scene = json.loads(self.scene.read_text())
            if scene.get('estado') != 'listo' or scene['ejecucion_id'] != state['ejecucion_id']:
                return
            pose = state['pose_observada']
            if len(pose) != 3 or not all(math.isfinite(v) for v in pose):
                raise ValueError('Pose no válida')
            request = {'id': uuid4().hex, 'ejecucion_id': scene['ejecucion_id'],
                'modo': self.mode, 'episodio': scene['episodio'], 'pose': pose,
                'fuente_pose': state['fuente_pose'], 'scan_ns': state['scan_ns']}
            guardar_json(self.root/'solicitudes'/f"{request['id']}.json", request)
            self.last_scan = state['scan_ns']
            self.pending = request, time.perf_counter()
        except (OSError, ValueError, KeyError) as exc:
            self.get_logger().error(str(exc))


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = None
    try:
        node = AgenteAStar()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.stop()
            node.trace.close()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
