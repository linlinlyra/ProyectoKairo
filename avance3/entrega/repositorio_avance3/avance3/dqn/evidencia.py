"""Regenera las curvas DQN y presenta los parámetros del modelo entrenado."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'entorno_gym'))
from kairo_gym.dqn import QNetwork
from kairo_gym.policy import NumpyPolicy
from kairo_gym.train import plot_history


def main():
    run = ROOT / 'resultados/dqn/entrenamiento_001'
    output = ROOT / 'resultados/avance3/dqn'
    output.mkdir(parents=True, exist_ok=True)
    config = json.loads((run / 'configuracion.json').read_text())
    policy = NumpyPolicy(ROOT / 'modelos/dqn/politica.npz')
    with (run / 'historial.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    history = [
        {**row, 'episodio': int(row['episodio']), 'recompensa': float(row['recompensa']),
         'epsilon': float(row['epsilon']),
         'perdida_media': float(row['perdida_media']) if row['perdida_media'] else None}
        for row in rows
    ]
    if [r['episodio'] for r in history] != list(range(1, config['episodios_objetivo'] + 1)):
        raise ValueError('El historial no contiene todos los episodios de entrenamiento')
    print(QNetwork())
    param_count = sum(tensor.size for tensor in policy.arrays.values())
    if param_count != config['parametros']:
        raise ValueError('Los pesos desplegados y la arquitectura entrenada difieren')
    print(f'Parámetros entrenables: {param_count:,}')
    plot_history(history, output / 'curvas_entrenamiento.png')
    blocks = []
    for start in range(0, len(history), 100):
        block = history[start:start + 100]
        blocks.append({'desde': block[0]['episodio'], 'hasta': block[-1]['episodio'],
                       'tasa_exito': sum(r['resultado'] == 'meta' for r in block) / len(block)})
    data = {'parametros': param_count, 'episodios': len(history), 'configuracion': config,
            'politica_desplegada': policy.metadata,
            'exito_entrenamiento_por_bloque': blocks}
    (output / 'entrenamiento.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
