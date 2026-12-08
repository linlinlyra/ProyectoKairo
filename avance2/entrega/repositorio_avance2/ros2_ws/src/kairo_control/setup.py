from setuptools import find_packages, setup

setup(
    name='kairo_control', version='0.1.0', packages=find_packages(),
    data_files=[('share/ament_index/resource_index/packages', ['resource/kairo_control']),
                ('share/kairo_control', ['package.xml']),
                ('share/kairo_control/config', ['config/escenario_inicial.json']),
                ('share/kairo_control/launch', ['launch/kairo.launch.py'])],
    install_requires=['setuptools'], zip_safe=True,
    maintainer='Equipo Kairo', maintainer_email='kairo@example.com',
    description='Sensores y control de Kairo', license='Apache-2.0',
    entry_points={'console_scripts': [
        'emulador_sensores = kairo_control.emulador_sensores:main',
        'estado = kairo_control.estado:main',
        'gestor_episodios = kairo_control.gestor_episodios:main',
        'monitor_episodios = kairo_control.monitor_episodios:main',
        'agente_dqn = kairo_control.agente_dqn:main',
    ]},
)
