import copy,json,math,sys
from pathlib import Path
import rclpy
from sensor_msgs.msg import LaserScan
from rclpy.qos import qos_profile_sensor_data
from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios,guardar_json
from kairo_control.monitor_episodios import minimo_centro


def main():
    root=Path(sys.argv[1]);rclpy.init();node=GestorEpisodios();latest=[None]
    node.create_subscription(LaserScan,'/scan',lambda m:latest.__setitem__(0,m),qos_profile_sensor_data)
    results=[]
    try:
        for angle in (-.62919,0.,.62919):
            data=crear_escenario(4200,9);data['robot']['yaw_rad']=angle
            scene=node.aplicar(data,root/'simulacion')
            node.esperar(lambda:latest[0] is not None and latest[0].header.stamp.sec*10**9+latest[0].header.stamp.nanosec>scene['inicio_sim_ns']+600_000_000)
            scan=latest[0];raw=[float(v) for v in scan.ranges]
            i=min(range(len(raw)),key=lambda i:raw[i])
            record={'yaw':angle,'pose_mundo':node.poses['Kairo'][1],
                'angle_min':scan.angle_min,'angle_increment':scan.angle_increment,
                'min_raw':raw[i],'angulo_min_raw':scan.angle_min+i*scan.angle_increment,
                'min_centro':minimo_centro(scan),'ranges':raw,'escenario':scene}
            results.append(record);print(json.dumps({k:v for k,v in record.items() if k not in ('ranges','escenario')}),flush=True)
        guardar_json(root/'diagnostico.json',results)
    finally:
        node.destroy_node();rclpy.shutdown()


if __name__=='__main__':main()
