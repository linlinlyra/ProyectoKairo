from pathlib import Path
import unittest
import numpy as np
import torch
from kairo_gym.gazebo_env import transition_reward
from kairo_gym.dqn import DQNAgent
from kairo_gym.policy import NumpyPolicy
from kairo_gym.warm_start import warm_start


class TestContrato(unittest.TestCase):
    def test_recompensa_y_prioridad_terminal(self):
        reward, terminated, truncated, reason, parts = transition_reward(1., .9, .5, [1.]*5, 1)
        self.assertAlmostEqual(reward, 1.95)
        self.assertFalse(terminated or truncated)
        result = transition_reward(.16, .14, .12, [.1]*5, 300)
        self.assertTrue(result[1])
        self.assertFalse(result[2])
        self.assertEqual(result[3], 'colision')
        self.assertAlmostEqual(result[4]['terminal'], -150.)
        result = transition_reward(.16, .14, .3, [1.]*5, 300)
        self.assertEqual(result[3], 'meta')
        self.assertFalse(result[2])
        result = transition_reward(1., .9, .3, [1.]*5, 300)
        self.assertFalse(result[1])
        self.assertTrue(result[2])

    def test_warm_start_conserva_q_y_replay_nuevo(self):
        path = Path(__file__).resolve().parents[1]/'modelos/dqn/politica.npz'
        policy = NumpyPolicy(path)
        agent = DQNAgent()
        warm_start(agent, path)
        rng = np.random.default_rng(42)
        for _ in range(20):
            observation = rng.uniform(0., 1., 7).astype(np.float32)
            observation[-1] = rng.uniform(-1., 1.)
            with torch.no_grad():
                values = agent.online(torch.from_numpy(observation)).numpy()
            np.testing.assert_allclose(values, policy.q_values(observation), atol=1e-4, rtol=1e-5)
        self.assertEqual(agent.replay.size, 0)
        self.assertEqual(agent.total_steps, 0)
        self.assertEqual(len(agent.optimizer.state), 0)


if __name__ == '__main__':
    unittest.main()
