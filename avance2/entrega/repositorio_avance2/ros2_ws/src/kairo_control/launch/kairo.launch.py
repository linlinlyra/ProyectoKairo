"""Gazebo Jetty, bridge, sensores y estado para episodios de Kairo."""
import os
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.conditions import IfCondition


def iniciar(context):
    proyecto = Path(LaunchConfiguration('proyecto').perform(context))
    headless = LaunchConfiguration('headless').perform(context).lower() == 'true'
    salida_arg = LaunchConfiguration('salida').perform(context)
    salida = Path(salida_arg) if salida_arg else proyecto / 'resultados/wsl'
    pesos_arg = LaunchConfiguration('pesos').perform(context)
    pesos = Path(pesos_arg) if pesos_arg else proyecto / 'modelos/dqn/politica.npz'
    if sum(LaunchConfiguration(name).perform(context)=='true' for name in ('dqn','astar','difuso'))>1:
        raise ValueError('Habilitar solo un controlador: dqn, astar o difuso')
    fuzzy_config=LaunchConfiguration('config_difuso').perform(context) or str(proyecto/'ros2_ws/src/kairo_control/config/difuso_v1.json')
    resource_path = ':'.join([
        str(proyecto / 'modelos'),
        str(proyecto / 'modelos/turtlebot3_simulations/turtlebot3_gazebo/models'),
        os.environ.get('GZ_SIM_RESOURCE_PATH', ''),
    ])
    sim_args = ['gz', 'sim', '-r']
    if headless:
        sim_args += ['-s', '--headless-rendering']
    sim_args += [str(proyecto / 'mundos/arena_2x2_wsl.sdf')]
    return [
        ExecuteProcess(cmd=sim_args, output='screen',
                       additional_env={'GZ_SIM_RESOURCE_PATH': resource_path}),
        Node(package='ros_gz_bridge', executable='parameter_bridge', name='kairo_bridge',
             arguments=['/world/arena_2x2/control@ros_gz_interfaces/srv/ControlWorld',
                        '/world/arena_2x2/set_pose/blocking@ros_gz_interfaces/srv/SetEntityPose'],
             parameters=[{'config_file': str(proyecto / 'scripts/kairo_bridge.yaml')}], output='screen'),
        Node(package='kairo_control', executable='emulador_sensores',
             parameters=[{'use_sim_time': True,
                          'sigma': float(LaunchConfiguration('sigma_dist').perform(context))}], output='screen'),
        Node(package='kairo_control', executable='estado',
             parameters=[{'use_sim_time': True,
                          'fuente_pose': LaunchConfiguration('fuente_pose').perform(context),
                          'sigma_pos': float(LaunchConfiguration('sigma_pos').perform(context)),
                          'sigma_yaw': float(LaunchConfiguration('sigma_yaw').perform(context)),
                          'escenario': str(salida / 'escenario_actual.json')}], output='screen'),
        Node(package='kairo_control', executable='monitor_episodios',
             condition=IfCondition(LaunchConfiguration('monitor')),
             parameters=[{'use_sim_time': True, 'salida': str(salida),
                          'filtrar_aislados': LaunchConfiguration('filtrar_aislados_scan').perform(context)=='true',
                          'metodo': LaunchConfiguration('metodo').perform(context)}], output='screen'),
        Node(package='kairo_control', executable='agente_dqn',
             condition=IfCondition(LaunchConfiguration('dqn')),
             parameters=[{'use_sim_time': True, 'pesos': str(pesos)}], output='screen'),
        ExecuteProcess(condition=IfCondition(LaunchConfiguration('astar')),
             cmd=['python3', '-m', 'kairo_control.agente_astar', '--ros-args',
                  '-p', 'use_sim_time:=true', '-p', f'escenario:={salida / "escenario_actual.json"}',
                  '-p', f'intercambio:={LaunchConfiguration("intercambio_astar").perform(context)}',
                  '-p', f'modo:={LaunchConfiguration("modo_astar").perform(context)}'], output='screen'),
        ExecuteProcess(condition=IfCondition(LaunchConfiguration('difuso')),
             cmd=[LaunchConfiguration('python_difuso').perform(context), '-m', 'kairo_control.controlador_difuso',
                  '--ros-args','-p','use_sim_time:=true','-p',f'escenario:={salida / "escenario_actual.json"}',
                  '-p',f'config:={fuzzy_config}','-p',f'salida:={salida}',
                  '-p',f'modo:={LaunchConfiguration("modo_difuso").perform(context)}'],output='screen'),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('proyecto', default_value='/mnt/c/ProyectoKairo'),
        DeclareLaunchArgument('headless', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('salida', default_value=''),
        DeclareLaunchArgument('monitor', default_value='true', choices=['true', 'false']),
        DeclareLaunchArgument('filtrar_aislados_scan',default_value='false',choices=['true','false']),
        DeclareLaunchArgument('metodo', default_value='manual'),
        DeclareLaunchArgument('sigma_dist', default_value='0.01'),
        DeclareLaunchArgument('sigma_pos', default_value='0.005'),
        DeclareLaunchArgument('sigma_yaw', default_value='0.01'),
        DeclareLaunchArgument('fuente_pose', default_value='ruedas',
                              choices=['ruedas', 'mundo_idealizado']),
        DeclareLaunchArgument('dqn', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('pesos', default_value=''),
        DeclareLaunchArgument('astar', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('intercambio_astar', default_value=''),
        DeclareLaunchArgument('modo_astar', default_value='perfecto', choices=['perfecto', 'desactualizado']),
        DeclareLaunchArgument('difuso',default_value='false',choices=['true','false']),
        DeclareLaunchArgument('config_difuso',default_value=''),
        DeclareLaunchArgument('modo_difuso',default_value='continuo',choices=['continuo','discreto']),
        DeclareLaunchArgument('python_difuso',default_value=str(Path.home()/'kairo_gym_venv/bin/python')),
        OpaqueFunction(function=iniciar),
    ])
