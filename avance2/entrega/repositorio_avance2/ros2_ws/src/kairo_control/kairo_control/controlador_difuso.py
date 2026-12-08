"""Nodo difuso continuo/discretizado, un control por estado de 0,2 s."""
import hashlib
import json
from pathlib import Path
import time
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy,QoSProfile
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool,Float64,String
from std_srvs.srv import Trigger
from .politica_difusa import FuzzyPolicy,entradas_desde_estado,discretizar
from .politica_dqn import ACTION_TABLE


class ControladorDifuso(Node):
    def __init__(self):
        super().__init__('controlador_difuso')
        for name,default in [('config',''),('escenario',''),('salida',''),('modo','continuo')]:
            self.declare_parameter(name,default)
        self.policy=FuzzyPolicy(self.get_parameter('config').value)
        self.scene=Path(self.get_parameter('escenario').value)
        self.mode=self.get_parameter('modo').value
        if self.mode not in ('continuo','discreto'):
            raise ValueError('Modo difuso inválido')
        root=Path(self.get_parameter('salida').value)
        root.mkdir(parents=True,exist_ok=True)
        self.trace=(root/'acciones_difuso.jsonl').open('a',buffering=1)
        self.active=False; self.paused=False; self.uid=None; self.last_scan=None; self.last_cmd=None; self.cmd=None
        self.enable=self.create_publisher(Bool,'/model/Kairo/enable',10)
        self.latency=self.create_publisher(Float64,'/kairo/tiempo_decision_ms',10)
        latched=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(Bool,'/kairo/episodio_activo',self.active_cb,latched)
        self.create_subscription(String,'/kairo/estado_diagnostico',self.state_cb,10)
        self.create_service(Trigger,'/kairo/difuso/pausar',self.pause_cb)
        self.create_timer(.2,self.watchdog)

    def stop(self):
        if self.cmd is not None:
            self.cmd.publish(Twist()); self.destroy_publisher(self.cmd); self.cmd=None
        self.uid=self.last_scan=self.last_cmd=None
        self.policy.reset()

    def active_cb(self,msg):
        previous=self.active; self.active=msg.data
        if not self.active: self.stop()
        elif not previous: self.paused=False

    def pause_cb(self,request,response):
        self.paused=True; self.stop(); self.enable.publish(Bool(data=False))
        response.success=True; response.message='Difuso pausado y cmd_vel liberado'
        return response

    def watchdog(self):
        if self.cmd is not None and (self.last_cmd is None or self.get_clock().now().nanoseconds-self.last_cmd>600_000_000):
            self.cmd.publish(Twist())

    def state_cb(self,msg):
        if not self.active or self.paused: return
        state=json.loads(msg.data)
        now=self.get_clock().now().nanoseconds
        if not 0<=now-state['scan_ns']<=600_000_000 or state['scan_ns']==self.last_scan: return
        scene=json.loads(self.scene.read_text())
        if scene.get('estado')!='listo' or scene['ejecucion_id']!=state['ejecucion_id']: return
        if self.uid!=scene['ejecucion_id']:
            self.policy.reset(); self.uid=scene['ejecucion_id']
        inputs=entradas_desde_estado(state['estado'])
        start=time.perf_counter()
        v,w=self.policy.control_inputs(inputs,state['scan_ns']*1e-9)
        action=None
        if self.mode=='discreto':
            action=discretizar(v,w); v,w=ACTION_TABLE[action]
        duration=(time.perf_counter()-start)*1000
        if self.cmd is None: self.cmd=self.create_publisher(Twist,'/cmd_vel',10)
        command=Twist(); command.linear.x=float(v); command.angular.z=float(w)
        self.cmd.publish(command); self.last_cmd=now; self.last_scan=state['scan_ns']
        self.latency.publish(Float64(data=duration))
        self.trace.write(json.dumps({'ejecucion_id':self.uid,'scan_ns':state['scan_ns'],
            'publicacion_ns':now,'fuente_pose':state['fuente_pose'],'estado':state['estado'],
            'entradas':inputs.tolist(),'v':float(v),'w':float(w),'accion_discreta':action,
            'modo':self.policy.mode,'inferencia_ms':duration})+'\n')


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=None
    try:
        node=ControladorDifuso(); rclpy.spin(node)
    except KeyboardInterrupt: pass
    finally:
        if node is not None:
            node.stop(); node.trace.close(); node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()


if __name__=='__main__': main()
