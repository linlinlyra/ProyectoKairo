"""Prueba los pesos del Avance 1 en el Gymnasium actual, sin cambiar el despliegue."""
import argparse
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'entorno_gym'))
from kairo_gym.evaluate import evaluate
from kairo_gym.policy import NumpyPolicy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archivo_original', type=Path)
    parser.add_argument('--salida', type=Path, default=ROOT / 'resultados/avance3/dqn/revision_original.json')
    args = parser.parse_args()
    deployed = NumpyPolicy(ROOT / 'modelos/dqn/politica.npz')
    with ZipFile(args.archivo_original) as archive:
        weights = archive.read('dqn_run1/dqn_best.npz')
        evaluations = list(csv.DictReader(archive.read('dqn_run1/eval.csv').decode().splitlines()))
        historical = list(csv.DictReader(archive.read('dqn_run1/episodes.csv').decode().splitlines()))
    best = max(evaluations, key=lambda row: (float(row['success']), float(row['reward'])))
    with np.load(BytesIO(weights), allow_pickle=False) as old:
        arrays = {name: old[name.upper()].T if name.startswith('w') else old[name]
                  for name in deployed.arrays}
    keys = ('format_version', 'state_order', 'architecture', 'dt', 'actions')
    contract = {key: deployed.metadata[key] for key in keys}
    with TemporaryDirectory() as temp:
        path = Path(temp) / 'convertida.npz'
        np.savez(path, **arrays, metadata=json.dumps({**contract, 'episode': int(best['episode'])}))
        converted = NumpyPolicy(path)
        states = np.random.default_rng(0).uniform(0, 1, (32, 7)).astype(np.float32)
        states[:, -1] = 2 * states[:, -1] - 1
        for state in states:
            h1 = np.maximum(state @ arrays['w1'].T + arrays['b1'], 0)
            h2 = np.maximum(h1 @ arrays['w2'].T + arrays['b2'], 0)
            np.testing.assert_allclose(converted.q_values(state), h2 @ arrays['w3'].T + arrays['b3'],
                                       rtol=1e-6, atol=1e-5)
        original_result = evaluate(converted, seed=2026, noise=deployed.metadata['noise'])
    deployed_result = evaluate(deployed, seed=2026, noise=deployed.metadata['noise'])
    result = {
        'original_sha256': hashlib.sha256(weights).hexdigest(),
        'desplegado_sha256': hashlib.sha256(deployed.path.read_bytes()).hexdigest(),
        'episodios_entrenamiento_original': len(historical),
        'mejor_validacion_archivo_original': best,
        'semilla_comun_gym_actual': 2026,
        'conversion': 'Pesos W por capas transpuestos. Sesgos y orden del estado y acciones conservados.',
        'original_en_gym_actual': original_result,
        'desplegado_en_gym_actual': deployed_result,
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Original: {original_result["tasa_exito"]:.0%} | Desplegado: {deployed_result["tasa_exito"]:.0%}')


if __name__ == '__main__':
    main()
