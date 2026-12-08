from pathlib import Path
import tempfile
import unittest
import numpy as np
import torch
from kairo_gym.dqn import DQNAgent, DQNConfig
from kairo_gym.train_gazebo import verify_checkpoint


class TestCheckpointGazebo(unittest.TestCase):
    def test_recupera_actualizacion_adam_y_replay(self):
        torch.set_num_threads(1)
        agent = DQNAgent(DQNConfig(seed=4060, learning_rate=.0001))
        rng = np.random.default_rng(12)
        for i in range(64):
            state = rng.uniform(0.,1.,7).astype(np.float32)
            state[-1] = rng.uniform(-1.,1.)
            agent.observe(state, i%5, float(i%3-1), state.copy(), i%10 == 0)
        self.assertEqual(agent.updates, 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'checkpoint.pt'
            agent.checkpoint(path, 1, [{'episodio': 1}], [], (0.,0.), {})
            report = verify_checkpoint(agent, path)
            self.assertEqual(report['actualizaciones'], 1)
            self.assertTrue(report['optimizador'] and report['replay_y_muestreo'])


if __name__ == '__main__':
    unittest.main()
