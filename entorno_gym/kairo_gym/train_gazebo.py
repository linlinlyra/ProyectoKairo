"""Ajuste fino en Gazebo, con checkpoint por episodio y salida aislada."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
from filelock import FileLock
import numpy as np
import torch

from .dqn import DQNAgent, DQNConfig
from .gazebo_env import GazeboKairoEnv
from .policy import NumpyPolicy
from .train import write_json, write_csv
from .warm_start import warm_start


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def assert_same_tree(a, b):
    if isinstance(a, torch.Tensor):
        if not torch.equal(a.cpu(), b.cpu()):
            raise AssertionError('Tensor distinto tras restaurar')
    elif isinstance(a, dict):
        if a.keys() != b.keys():
            raise AssertionError('Claves distintas')
        for key in a:
            assert_same_tree(a[key], b[key])
    elif isinstance(a, (list, tuple)):
        if len(a) != len(b):
            raise AssertionError('Longitud distinta')
        for x, y in zip(a, b):
            assert_same_tree(x, y)
    elif a != b:
        raise AssertionError('Valor distinto tras restaurar')


def verify_checkpoint(agent, path):
    restored, data = DQNAgent.restore(path)
    duplicate, _ = DQNAgent.restore(path)
    assert_same_tree(agent.online.state_dict(), restored.online.state_dict())
    assert_same_tree(agent.target.state_dict(), restored.target.state_dict())
    assert_same_tree(agent.optimizer.state_dict(), restored.optimizer.state_dict())
    assert_same_tree(agent.rng.bit_generator.state, restored.rng.bit_generator.state)
    assert_same_tree(agent.replay.rng.bit_generator.state, restored.replay.rng.bit_generator.state)
    if (agent.total_steps, agent.updates, agent.replay.size, agent.replay.position) != (
            restored.total_steps, restored.updates, restored.replay.size, restored.replay.position):
        raise AssertionError('Contadores distintos')
    for name in ('states', 'next_states', 'actions', 'rewards', 'terminals'):
        np.testing.assert_array_equal(getattr(agent.replay, name)[:agent.replay.size],
                                      getattr(restored.replay, name)[:restored.replay.size])
    if restored.replay.size:
        count = min(64, restored.replay.size)
        assert_same_tree(restored.replay.sample(count, 'cpu'), duplicate.replay.sample(count, 'cpu'))
    return {'red_online': True, 'red_objetivo': True, 'optimizador': True,
            'replay_y_muestreo': True, 'rng_acciones': True,
            'episodios_checkpoint': data['completed'], 'pasos': agent.total_steps,
            'actualizaciones': agent.updates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--episodios', type=int, default=5, help='Total objetivo, no episodios adicionales al reanudar')
    parser.add_argument('--seed', type=int, default=4060)
    parser.add_argument('--learning-rate', type=float, default=.0001)
    parser.add_argument('--epsilon-inicial', type=float, default=.1)
    parser.add_argument('--reanudar', action='store_true')
    args = parser.parse_args()
    if args.episodios < 1 or args.seed < 0 or not 0 < args.learning_rate <= .01 or not .05 <= args.epsilon_inicial <= 1:
        parser.error('Parámetros inválidos')
    torch.set_num_threads(1)
    output = args.salida
    output.mkdir(parents=True, exist_ok=True)
    with FileLock(str(output/'.entrenamiento.lock'), timeout=0):
        initial = output/'politica_inicial.npz'
        model = output/'modelo_evaluado.sdf'
        world = output/'mundo_evaluado.sdf'
        policy = NumpyPolicy(initial)
        noise = policy.metadata.get('noise', {'sigma_dist': .01, 'sigma_pos': .005, 'sigma_yaw': .01})
        config = DQNConfig(seed=args.seed, learning_rate=args.learning_rate)
        run_config = {'fase': 'ajuste_fino_gazebo_pausado', 'dqn': asdict(config), 'ruido': noise,
            'epsilon_inicial': args.epsilon_inicial, 'sha256_inicial': sha256(initial),
            'sha256_modelo': sha256(model), 'sha256_mundo': sha256(world),
            'episodio_origen_pesos': policy.metadata['episode'], 'seleccion_mejor': False}
        checkpoint = output/'checkpoint_actual.pt'
        if args.reanudar:
            if json.loads((output/'configuracion.json').read_text()) != run_config:
                raise ValueError('La configuración o los archivos cambiaron; no mezclar ejecuciones')
            agent, data = DQNAgent.restore(checkpoint)
            history = data['history']
            completed = data['completed']
            if completed != len(history) or completed > args.episodios:
                raise ValueError('Objetivo inferior al checkpoint o historial incoherente')
        else:
            if checkpoint.exists() or (output/'configuracion.json').exists():
                raise FileExistsError('Usar salida nueva o --reanudar')
            agent = DQNAgent(config)
            warm_start(agent, initial)
            history, completed = [], 0
            write_json(output/'configuracion.json', run_config)
            agent.checkpoint(checkpoint, 0, history, [], (0.,0.), noise)
        # El checkpoint es la fuente de verdad si un cierre interrumpió los CSV.
        write_csv(output/'historial.csv', history)
        env = None
        current_rows, current_episode = [], completed+1
        start_wall = time.perf_counter()
        try:
            if completed < args.episodios:
                env = GazeboKairoEnv(output/'episodios', **noise)
            for episode in range(completed+1, args.episodios+1):
                current_episode, current_rows = episode, []
                epsilon = max(config.epsilon_min, args.epsilon_inicial*config.epsilon_decay**(episode-1))
                write_json(output/'estado.json', {'estado': 'ejecutando', 'episodio_actual': episode,
                    'completados': len(history), 'objetivo': args.episodios, 'pasos': agent.total_steps,
                    'actualizaciones': agent.updates})
                state, info = env.reset(seed=args.seed+episode,
                    options={'semilla_escenario': args.seed, 'episodio': episode})
                losses, total = [], 0.
                episode_start = time.perf_counter()
                while True:
                    action = agent.act(state, epsilon)
                    next_state, reward, terminated, truncated, info = env.step(action)
                    loss = agent.observe(state, action, reward, next_state, terminated)
                    total += reward
                    if loss is not None:
                        losses.append(loss)
                    current_rows.append({'paso': info['pasos'], 'accion': action, 'recompensa': reward,
                        'terminated': terminated, 'truncated': truncated, 'loss': loss,
                        'estado': json.dumps(state.tolist()), 'siguiente_estado': json.dumps(next_state.tolist()),
                        'scan_ns': info['scan_ns'], 'edad_scan_s': info['edad_scan_s'],
                        'distancia_meta_m': info['distancia_meta_m'], 'min_centro_m': info['min_centro_m']})
                    state = next_state
                    if terminated or truncated:
                        break
                record = {'episodio': episode, 'semilla': args.seed, 'ejecucion_id': info['ejecucion_id'],
                    'epsilon': epsilon, 'resultado': info['resultado'], 'pasos': info['pasos'],
                    'recompensa': total, 'loss_media': float(np.mean(losses)) if losses else None,
                    'tiempo_simulado_s': info['tiempo_simulado_s'], 'longitud_trayectoria_m': info['longitud_trayectoria_m'],
                    'wall_episodio_s': time.perf_counter()-episode_start,
                    'pasos_acumulados': agent.total_steps, 'actualizaciones': agent.updates}
                history.append(record)
                write_csv(output/f'transiciones_{episode:04d}.csv', current_rows)
                agent.checkpoint(checkpoint, episode, history, [], (0.,0.), noise)
                write_csv(output/'historial.csv', history)
                agent.export(output/'politica_actual.npz', episode,
                    phase='gazebo_finetune', base_training_episode=policy.metadata['episode'],
                    noise=noise, validation_selected=False, physics_sha256=run_config['sha256_modelo'])
                print(json.dumps(record), flush=True)
            restored_report = verify_checkpoint(agent, checkpoint)
            write_json(output/'verificacion_checkpoint.json', restored_report)
            # Regenerar también la exportación al reanudar un lote ya completo.
            agent.export(output/'politica_actual.npz', len(history), phase='gazebo_finetune',
                base_training_episode=policy.metadata['episode'], noise=noise,
                validation_selected=False, physics_sha256=run_config['sha256_modelo'])
            final = {'estado': 'completo', 'episodios': len(history), 'pasos': agent.total_steps,
                'actualizaciones': agent.updates, 'replay': agent.replay.size,
                'resultados_entrenamiento': {reason: sum(r['resultado'] == reason for r in history)
                    for reason in ('meta','colision','tiempo_agotado')},
                'wall_s_esta_invocacion': time.perf_counter()-start_wall,
                'sha256_politica_actual': sha256(output/'politica_actual.npz'),
                'sha256_inicial': run_config['sha256_inicial'],
                'alcance': 'Resultados de entrenamiento con exploración; no estiman éxito en evaluación.'}
            write_json(output/'estado.json', final)
            print(json.dumps(final, indent=2), flush=True)
        except BaseException as exc:
            if current_rows:
                write_csv(output/f'transiciones_{current_episode:04d}_interrumpido_{time.time_ns()}.csv', current_rows)
            write_json(output/'estado.json', {'estado': 'interrumpido', 'completados_checkpoint': len(history),
                'episodio_interrumpido': current_episode, 'error': str(exc),
                'nota': 'Reanudar desde checkpoint: las transiciones del episodio no confirmado no se recuperan.'})
            raise
        finally:
            if env is not None:
                env.close()


if __name__ == '__main__':
    main()
