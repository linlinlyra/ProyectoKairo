"""Pruebas funcionales sintéticas; no estima éxito ni entrena una política."""
import json
from pathlib import Path
import sys
import time
import numpy as np
from kairo_gym.gazebo_env import GazeboKairoEnv
from kairo_gym.escenarios import crear_escenario
from kairo_gym.dqn import DQNAgent
from kairo_gym.warm_start import warm_start


def scenario(index, goal=(.6,.5), front=False):
    data = crear_escenario(4050, index)
    data['robot'].update(x=0., y=0., yaw_rad=0.)
    data['meta'].update(x=goal[0], y=goal[1])
    for obj, (x,y) in zip(data['obstaculos'], [(-.8,-.8),(-.8,0.),(-.8,.8),(.8,-.8),(.8,0.),(.8,.8)]):
        obj.update(x=x, y=y)
    if front:
        data['obstaculos'][0].update(x=.215,y=0.)
    data['verificacion'] = 'Escenario sintético para probar contrato Gym/ROS, no evaluar política'
    return data


def main():
    root = Path(sys.argv[1])
    policy = Path(sys.argv[2])
    env = GazeboKairoEnv(root/'episodios')
    records = []
    agent = DQNAgent()
    metadata = warm_start(agent, policy)
    try:
        obs, info = env.reset(seed=4050, options={'escenario': scenario(1)})
        assert env.observation_space.contains(obs)
        first_uuid = info['ejecucion_id']
        for action in range(5):
            previous = obs.copy()
            start = time.perf_counter()
            obs, reward, terminated, truncated, info = env.step(action)
            assert env.observation_space.contains(obs)
            assert np.isfinite(reward)
            assert not (terminated or truncated), info
            assert abs(info['avance_fisica_s']-.2) <= .002
            assert 0 <= info['edad_scan_s'] <= .22
            agent.observe(previous, action, reward, obs, terminated)
            records.append({'accion': action, 'wall_s': time.perf_counter()-start,
                            'recompensa': reward, **info})
        assert agent.replay.size == 5 and agent.updates == 0
        (root/'pasos_acciones.json').write_text(json.dumps(records, indent=2)+'\n')
        _, goal_reset = env.reset(seed=4051, options={'escenario': scenario(2, goal=(.16,0.))})
        assert goal_reset['ejecucion_id'] != first_uuid
        assert goal_reset['distancia_meta_m'] >= .15
        for _ in range(10):
            _, _, terminated, truncated, goal = env.step(0)
            if terminated or truncated:
                break
        assert terminated and not truncated and goal['resultado'] == 'meta', goal
        _, collision_reset = env.reset(seed=4052, options={'escenario': scenario(3, front=True)})
        assert collision_reset['min_centro_m'] >= .13
        for _ in range(10):
            _, _, terminated, truncated, collision = env.step(0)
            if terminated or truncated:
                break
        assert terminated and not truncated and collision['resultado'] == 'colision', collision
        _, _ = env.reset(seed=4053, options={'escenario': scenario(4)})
        env.steps = 299  # Prueba del borde del contador, no episodio completo de 60 s.
        _, _, terminated, truncated, timeout = env.step(0)
        assert not terminated and truncated and timeout['resultado'] == 'tiempo_agotado', timeout
        result = {'tipo': 'Prueba funcional sintética; no evaluación de éxito ni entrenamiento.',
            'acciones': records, 'meta': goal, 'colision': collision,
            'limite_contador_sintetico': timeout, 'transiciones_replay': agent.replay.size,
            'actualizaciones_optimizador': agent.updates, 'episodio_origen_pesos': metadata['episode'],
            'reinicios_distintos': len({first_uuid,goal['ejecucion_id'],collision['ejecucion_id'],timeout['ejecucion_id']})}
        (root/'verificacion.json').write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps({'resultado': 'pruebas funcionales completas', 'pasos': len(records),
                          'reinicios': result['reinicios_distintos'], 'replay': agent.replay.size}, indent=2), flush=True)
    finally:
        env.close()


if __name__ == '__main__':
    main()
