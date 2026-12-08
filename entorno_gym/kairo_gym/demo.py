"""Prueba aleatoria del entorno; no entrena una política."""
import argparse
import json
from pathlib import Path
import time

import numpy as np
from .env import KairoEnv


def main():
    parser = argparse.ArgumentParser(description='Prueba aleatoria reproducible de Kairo Gym')
    parser.add_argument('--episodios', type=int, default=20)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--salida', type=Path)
    args = parser.parse_args()
    if args.episodios < 1 or args.seed < 0:
        parser.error('episodios debe ser positivo y seed no negativa')
    rng = np.random.default_rng(args.seed)
    env = KairoEnv()
    results, steps = [], 0
    start = time.perf_counter()
    try:
        for episode in range(1, args.episodios+1):
            env.reset(seed=args.seed+episode, options={'semilla_escenario': args.seed, 'episodio': episode})
            total = 0.
            while True:
                _, reward, terminated, truncated, info = env.step(int(rng.integers(5)))
                total += reward
                steps += 1
                if terminated or truncated:
                    break
            results.append({'episodio': episode, 'resultado': info['resultado'], 'recompensa': total,
                            'pasos': info['pasos'], 'longitud_m': info['longitud_trayectoria_m']})
    finally:
        env.close()
    elapsed = time.perf_counter()-start
    report = {'politica': 'aleatoria_sin_entrenar', 'semilla_escenarios': args.seed,
              'episodios': results, 'exitos': sum(r['resultado'] == 'meta' for r in results),
              'pasos_totales': steps, 'segundos_reales': elapsed, 'pasos_por_segundo': steps/elapsed}
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
