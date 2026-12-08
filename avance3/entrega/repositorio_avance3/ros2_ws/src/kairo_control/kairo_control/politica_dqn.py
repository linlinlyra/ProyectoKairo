"""Inferencia NumPy portátil, sin PyTorch, para la red Q de Kairo."""
import json
from pathlib import Path

import numpy as np

STATE_ORDER = ['r0/2', 'r1/2', 'r2/2', 'r3/2', 'r4/2', 'd_meta/2.83', 'angulo_meta/pi']
ACTION_TABLE = [[.15, 0.], [.15, .5], [.05, 1.2], [.15, -.5], [.05, -1.2]]
SHAPES = {'w1': (64, 7), 'b1': (64,), 'w2': (64, 64), 'b2': (64,), 'w3': (5, 64), 'b3': (5,)}


class NumpyPolicy:
    def __init__(self, path):
        self.path = Path(path)
        with np.load(self.path, allow_pickle=False) as archive:
            self.metadata = json.loads(str(archive['metadata'].item()))
            self.arrays = {name: np.array(archive[name], dtype=np.float32, copy=True) for name in SHAPES}
        if (self.metadata.get('format_version') != 1 or
                self.metadata.get('state_order') != STATE_ORDER or
                self.metadata.get('architecture') != [7, 64, 64, 5] or
                self.metadata.get('dt') != .2 or
                self.metadata.get('actions') != ACTION_TABLE):
            raise ValueError('La política no coincide con el contrato de Kairo')
        for name, shape in SHAPES.items():
            if self.arrays[name].shape != shape or not np.isfinite(self.arrays[name]).all():
                raise ValueError(f'Pesos inválidos: {name}')

    def q_values(self, observation):
        x = np.asarray(observation, dtype=np.float32)
        if x.shape != (7,) or not np.isfinite(x).all():
            raise ValueError('Se necesitan siete valores finitos')
        if np.any(x[:6] < -1e-6) or np.any(x[:6] > 1+1e-6) or abs(x[6]) > 1+1e-6:
            raise ValueError('Estado fuera de los intervalos normalizados')
        p = self.arrays
        x = np.maximum(p['w1'] @ x + p['b1'], 0)
        x = np.maximum(p['w2'] @ x + p['b2'], 0)
        values = p['w3'] @ x + p['b3']
        if not np.isfinite(values).all():
            raise ValueError('Valores Q no finitos')
        return values

    def act(self, observation):
        return int(np.argmax(self.q_values(observation)))
