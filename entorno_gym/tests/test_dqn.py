import importlib.util
from pathlib import Path
import tempfile
import unittest

import numpy as np

TORCH_AVAILABLE = importlib.util.find_spec('torch') is not None
if TORCH_AVAILABLE:
    import torch
    from kairo_gym.dqn import DQNAgent, DQNConfig, QNetwork, ReplayBuffer, bellman_targets, epsilon_after
    from kairo_gym.policy import NumpyPolicy


@unittest.skipUnless(TORCH_AVAILABLE, 'Requiere la dependencia opcional PyTorch')
class TestDQN(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)

    def test_architecture_and_parameter_count(self):
        net = QNetwork()
        self.assertEqual(sum(p.numel() for p in net.parameters()), 4997)
        self.assertEqual(tuple(net(torch.zeros(2, 7)).shape), (2, 5))

    def test_terminal_vs_time_limit_bootstrap(self):
        result = bellman_targets(torch.tensor([1., 1.]), torch.tensor([True, False]),
                                 torch.tensor([10., 10.]), .99)
        torch.testing.assert_close(result, torch.tensor([1., 10.9]))

    def test_epsilon(self):
        cfg = DQNConfig()
        self.assertEqual(epsilon_after(0, cfg), 1)
        self.assertEqual(epsilon_after(1, cfg), .995)
        self.assertEqual(epsilon_after(600, cfg), .05)
        self.assertEqual(epsilon_after(3000, cfg), .05)

    def test_replay_ring_and_distinct_sample(self):
        replay = ReplayBuffer(4, 42)
        for i in range(6):
            replay.add(np.full(7, i, dtype=np.float32), i % 5, float(i), np.zeros(7), False)
        self.assertEqual(replay.size, 4)
        states, *_ = replay.sample(4, 'cpu')
        self.assertEqual(set(states[:, 0].tolist()), {2., 3., 4., 5.})

    def test_target_is_frozen_then_hard_updated(self):
        cfg = DQNConfig(batch_size=4, replay_capacity=16, target_interval=5)
        agent = DQNAgent(cfg)
        initial = {k: v.clone() for k, v in agent.target.state_dict().items()}
        obs = np.full(7, .2, dtype=np.float32)
        for _ in range(4):
            agent.observe(obs, 0, 1., obs, False)
        for name, value in agent.target.state_dict().items():
            torch.testing.assert_close(value, initial[name], atol=0, rtol=0)
        self.assertTrue(any(not torch.equal(value, initial[name]) for name, value in agent.online.state_dict().items()))
        agent.observe(obs, 0, 1., obs, False)
        for name, value in agent.target.state_dict().items():
            torch.testing.assert_close(value, agent.online.state_dict()[name], atol=0, rtol=0)

    def test_numpy_export_matches_torch_and_ros_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            agent = DQNAgent()
            target = Path(directory) / 'policy.npz'
            agent.export(target, 300)
            policy = NumpyPolicy(target)
            rng = np.random.default_rng(42)
            samples = rng.random((10, 7), dtype=np.float32)
            samples[:, 6] = samples[:, 6]*2-1
            for obs in samples:
                with torch.no_grad():
                    expected = agent.online(torch.from_numpy(obs)).numpy()
                np.testing.assert_allclose(policy.q_values(obs), expected, atol=1e-6, rtol=1e-5)
            with self.assertRaises(ValueError):
                policy.act([2.]*7)
            source = Path(__file__).resolve().parents[2] / 'ros2_ws/src/kairo_control/kairo_control/politica_dqn.py'
            if source.exists():
                spec = importlib.util.spec_from_file_location('politica_ros', source)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                ros_policy = module.NumpyPolicy(target)
                for obs in samples:
                    np.testing.assert_array_equal(ros_policy.q_values(obs), policy.q_values(obs))

    def test_checkpoint_restores_replay_optimizer_and_rng(self):
        cfg = DQNConfig(batch_size=4, replay_capacity=16, target_interval=5)
        agent = DQNAgent(cfg)
        obs = np.full(7, .2, dtype=np.float32)
        for i in range(8):
            agent.observe(obs, i % 5, 1., obs, False)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'checkpoint.pt'
            agent.checkpoint(target, 2, [], [], (0., -100.), {})
            restored, data = DQNAgent.restore(target)
            self.assertEqual(data['completed'], 2)
            self.assertEqual(agent.act(obs, .5), restored.act(obs, .5))
            self.assertEqual(agent.observe(obs, 1, 2., obs, True), restored.observe(obs, 1, 2., obs, True))
            for name, value in agent.online.state_dict().items():
                torch.testing.assert_close(value, restored.online.state_dict()[name], atol=0, rtol=0)

    def test_resume_does_not_overwrite_newer_history(self):
        from kairo_gym.train import run_training
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            agent = DQNAgent()
            agent.export(root / 'politica_mejor.npz', 2)
            agent.checkpoint(root / 'checkpoint.pt', 2, [], [], (0., -100.), {})
            (root / 'historial.csv').write_text('episodio,recompensa\n3,0\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'posteriores'):
                run_training(root, episodes=3, resume=root / 'checkpoint.pt')


if __name__ == '__main__':
    unittest.main()
