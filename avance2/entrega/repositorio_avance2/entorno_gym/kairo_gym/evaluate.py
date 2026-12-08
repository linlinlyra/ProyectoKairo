"""Evaluación greedy en escenarios reproducibles, sin exploración."""
import argparse
import json
from pathlib import Path

import numpy as np

from .env import KairoEnv
from .policy import NumpyPolicy


def evaluate(policy, seed=2027, episodes=20, noise=None):
    env = KairoEnv(**(noise or {}))
    records = []
    rng = np.random.default_rng(seed)
    try:
        for episode in range(1, episodes+1):
            obs, _ = env.reset(seed=seed+episode,
                               options={'semilla_escenario': seed, 'episodio': episode})
            total = 0.
            while True:
                action = policy.act(obs) if policy is not None else int(rng.integers(5))
                obs, reward, terminated, truncated, info = env.step(action)
                total += reward
                if terminated or truncated:
                    break
            records.append({'episodio': episode, 'resultado': info['resultado'],
                            'recompensa': total, 'pasos': info['pasos'],
                            'tiempo_simulado_s': info['tiempo_simulado_s'],
                            'longitud_m': info['longitud_trayectoria_m']})
    finally:
        env.close()
    return {'semilla': seed, 'episodios': records,
            'tasa_exito': sum(r['resultado'] == 'meta' for r in records)/episodes,
            'colisiones': sum(r['resultado'] == 'colision' for r in records),
            'tiempos_agotados': sum(r['resultado'] == 'tiempo_agotado' for r in records),
            'recompensa_media': float(np.mean([r['recompensa'] for r in records]))}


def main():
    parser = argparse.ArgumentParser(description='Evaluar política DQN en Gymnasium con epsilon cero')
    parser.add_argument('pesos', type=Path)
    parser.add_argument('--episodios', type=int, default=20)
    parser.add_argument('--seed', type=int, default=2027)
    parser.add_argument('--salida', type=Path)
    args = parser.parse_args()
    if args.episodios < 1 or args.seed < 0:
        parser.error('Episodios positivos y semilla no negativa')
    policy = NumpyPolicy(args.pesos)
    result = evaluate(policy, args.seed, args.episodios, policy.metadata.get('noise'))
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
