"""Entrenamiento reproducible del DQN, checkpoints y curvas del proyecto."""
import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import platform
import shutil
import signal
import time

from filelock import FileLock
import numpy as np
import torch

from .dqn import DQNAgent, DQNConfig, epsilon_after
from .env import KairoEnv
from .evaluate import evaluate
from .policy import NumpyPolicy


def write_json(path, data):
    tmp = path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    tmp.replace(path)


def write_csv(path, rows):
    if not rows:
        return
    tmp = path.with_name(path.name+'.tmp')
    with tmp.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def plot_history(history, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    episodes = np.array([r['episodio'] for r in history])
    returns = np.array([r['recompensa'] for r in history])
    means = np.array([np.mean(returns[max(0, i-49):i+1]) for i in range(len(returns))])
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), constrained_layout=True)
    axes[0, 0].plot(episodes, returns, color='#cbd5e1', linewidth=.65, label='Por episodio')
    axes[0, 0].plot(episodes, means, color='#147d92', label='Media móvil de 50')
    axes[0, 0].set_ylabel('Recompensa')
    axes[0, 0].legend()
    axes[0, 1].plot(episodes, [r['epsilon'] for r in history], color='#bd6b14')
    axes[0, 1].set_ylabel('Epsilon usado')
    blocks = [history[i:i+100] for i in range(0, len(history), 100)]
    axes[1, 0].bar([b[-1]['episodio'] for b in blocks],
                   [100*sum(r['resultado'] == 'meta' for r in b)/len(b) for b in blocks],
                   width=70, color='#27805c')
    axes[1, 0].set_ylabel('Éxito de entrenamiento por bloque (%)')
    axes[1, 0].set_ylim(0, 100)
    axes[1, 1].plot(episodes, [r['perdida_media'] if r['perdida_media'] is not None else np.nan
                              for r in history], color='#4d61ab', linewidth=.9)
    axes[1, 1].set_ylabel('Pérdida Huber media')
    for axis in axes.flat:
        axis.set_xlabel('Episodio')
        axis.grid(alpha=.18)
    fig.suptitle('Entrenamiento DQN de Kairo')
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run_training(output, episodes=1500, config=None, resume=None, device='cpu',
                 validation_episodes=20, publish=None, should_stop=lambda: False):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    noise = {'sigma_dist': .01, 'sigma_pos': .005, 'sigma_yaw': .01}
    started = time.perf_counter()
    with FileLock(str(output / '.training.lock'), timeout=0):
        if resume:
            if Path(resume).resolve().parent != output.resolve():
                raise ValueError('Reanudar en el mismo directorio del checkpoint')
            agent, data = DQNAgent.restore(resume, device)
            history, validation = data['history'], data['validation']
            completed, best_score, noise = data['completed'], tuple(data['best_score']), data['noise']
            saved_history = output / 'historial.csv'
            if saved_history.exists():
                with saved_history.open(newline='', encoding='utf-8') as stream:
                    rows = list(csv.DictReader(stream))
                if rows and int(rows[-1]['episodio']) > completed:
                    raise ValueError('El directorio contiene episodios posteriores; reanudar checkpoint_actual.pt')
            best_path = output / 'politica_mejor.npz'
            if not best_path.exists() or NumpyPolicy(best_path).metadata['episode'] > completed:
                raise ValueError('Conservar politica_mejor.npz del mismo checkpoint para reanudar')
            if config is not None and asdict(config) != asdict(agent.config):
                raise ValueError('Los hiperparámetros no coinciden con el checkpoint')
        else:
            if any(p.name != '.training.lock' for p in output.iterdir()):
                raise ValueError('El directorio ya contiene resultados; usar otro o --reanudar')
            agent = DQNAgent(config or DQNConfig(), device)
            history, validation, completed, best_score = [], [], 0, (-1., -math.inf)
        if episodes <= completed:
            raise ValueError('El total de episodios debe superar los ya completados')
        torch.set_num_threads(1)
        config = agent.config
        write_json(output / 'configuracion.json', {
            'dqn': asdict(config), 'episodios_objetivo': episodes, 'noise': noise,
            'arquitectura': [7, 64, 64, 5], 'parametros': 4997,
            'validacion_semilla': 2026, 'prueba_semilla': 2027,
            'validacion_episodios': validation_episodes,
            'dispositivo': str(agent.device), 'python': platform.python_version(),
            'torch': str(torch.__version__), 'numpy': np.__version__,
            'fecha_utc': datetime.now(timezone.utc).isoformat(),
            'reanudar_desde': str(resume) if resume else None,
        })
        env = KairoEnv(**noise)

        def checkpoint(number):
            agent.checkpoint(output / 'checkpoint_actual.pt', number, history, validation, best_score, noise)
            agent.export(output / 'politica_actual.npz', number, noise=noise)
            write_csv(output / 'historial.csv', history)
            write_csv(output / 'validacion.csv', validation)
            plot_history(history, output / 'curvas.png')
            if number == 300:
                shutil.copyfile(output / 'checkpoint_actual.pt', output / 'checkpoint_0300.pt')
                shutil.copyfile(output / 'curvas.png', output / 'curvas_0300.png')
                shutil.copyfile(output / 'politica_actual.npz', output / 'politica_0300.npz')

        try:
            for episode in range(completed+1, episodes+1):
                epsilon = epsilon_after(episode-1, config)
                obs, _ = env.reset(seed=config.seed+episode,
                                   options={'semilla_escenario': config.seed, 'episodio': episode})
                total, losses = 0., []
                while True:
                    action = agent.act(obs, epsilon)
                    next_obs, reward, terminated, truncated, info = env.step(action)
                    loss = agent.observe(obs, action, reward, next_obs, terminated)
                    obs, total = next_obs, total+reward
                    if loss is not None:
                        losses.append(loss)
                    if terminated or truncated:
                        break
                completed = episode
                history.append({'episodio': episode, 'recompensa': total, 'epsilon': epsilon,
                                'epsilon_siguiente': epsilon_after(episode, config),
                                'resultado': info['resultado'], 'pasos': info['pasos'],
                                'longitud_m': info['longitud_trayectoria_m'],
                                'perdida_media': float(np.mean(losses)) if losses else None,
                                'pasos_acumulados': agent.total_steps})
                if episode % 100 == 0 or episode == episodes or should_stop():
                    agent.export(output / 'politica_actual.npz', episode, noise=noise)
                    metrics = evaluate(NumpyPolicy(output / 'politica_actual.npz'), 2026, validation_episodes, noise)
                    score = (metrics['tasa_exito'], metrics['recompensa_media'])
                    validation.append({'episodio': episode, 'tasa_exito': score[0],
                                       'recompensa_media': score[1], 'colisiones': metrics['colisiones']})
                    if score > best_score:
                        best_score = score
                        agent.export(output / 'politica_mejor.npz', episode, noise=noise,
                                     validation_seed=2026, validation_success=score[0])
                    checkpoint(episode)
                if episode % 10 == 0 or episode == episodes or should_stop():
                    recent = history[-50:]
                    status = {'estado': 'entrenando', 'episodios_completados': episode,
                              'episodios_objetivo': episodes, 'pasos': agent.total_steps,
                              'epsilon_siguiente': epsilon_after(episode, config),
                              'recompensa_media_50': float(np.mean([r['recompensa'] for r in recent])),
                              'exito_ultimos_50': sum(r['resultado'] == 'meta' for r in recent)/len(recent),
                              'mejor_validacion': best_score[0] if best_score[0] >= 0 else None,
                              'segundos_esta_sesion': time.perf_counter()-started}
                    write_json(output / 'estado.json', status)
                    print(json.dumps(status), flush=True)
                if should_stop():
                    break
        except BaseException as exc:
            write_json(output / 'estado.json', {'estado': 'error', 'detalle': str(exc),
                                               'episodios_completados': completed,
                                               'checkpoint': str(output / 'checkpoint_actual.pt')})
            raise
        finally:
            env.close()
        finished = completed >= episodes
        test = None
        if finished:
            selected = NumpyPolicy(output / 'politica_mejor.npz')
            test = {'dqn': evaluate(selected, 2027, 20, noise),
                    'aleatorio': evaluate(None, 2027, 20, noise),
                    'politica_elegida_episodio': selected.metadata['episode'],
                    'criterio_seleccion': 'tasa de éxito y recompensa en validación semilla 2026; prueba semilla 2027 separada'}
            write_json(output / 'evaluacion_gym.json', test)
            if publish:
                destination = Path(publish)
                destination.parent.mkdir(parents=True, exist_ok=True)
                tmp = destination.with_name(destination.name+'.tmp')
                shutil.copyfile(output / 'politica_mejor.npz', tmp)
                tmp.replace(destination)
        final = {'estado': 'completo' if finished else 'detenido_con_checkpoint',
                 'episodios_completados': completed, 'pasos': agent.total_steps,
                 'epsilon_siguiente': epsilon_after(completed, config),
                 'mejor_validacion': best_score[0],
                 'prueba_gym_exito': test['dqn']['tasa_exito'] if test else None,
                 'segundos_esta_sesion': time.perf_counter()-started,
                 'checkpoint': str(output / 'checkpoint_actual.pt')}
        write_json(output / 'estado.json', final)
        print(json.dumps(final), flush=True)
        return final


def main():
    parser = argparse.ArgumentParser(description='Entrenar el DQN de Kairo')
    parser.add_argument('--episodios', type=int, default=1500)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--lr', type=float)
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--reanudar', type=Path)
    parser.add_argument('--device', default='cpu', choices=['cpu', 'cuda'])
    parser.add_argument('--validacion-episodios', type=int, default=20)
    parser.add_argument('--publicar', type=Path)
    args = parser.parse_args()
    if args.episodios < 1 or args.validacion_episodios < 1 or (args.seed is not None and args.seed < 0):
        parser.error('Episodios positivos y semilla no negativa')
    if args.lr is not None and (not math.isfinite(args.lr) or args.lr <= 0):
        parser.error('lr debe ser positiva y finita')
    cfg = None if args.reanudar else DQNConfig(seed=args.seed if args.seed is not None else 42,
                                              learning_rate=args.lr if args.lr is not None else .001)
    if args.reanudar and (args.seed is not None or args.lr is not None):
        parser.error('Al reanudar se conservan seed y lr del checkpoint')
    stop = {'value': False}

    def request_stop(signum, frame):
        stop['value'] = True
        print('Guardando al terminar el episodio actual...', flush=True)

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    run_training(args.salida, args.episodios, cfg, args.reanudar, args.device,
                 args.validacion_episodios, args.publicar, lambda: stop['value'])


if __name__ == '__main__':
    main()
