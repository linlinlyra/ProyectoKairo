from copy import deepcopy
import importlib.util
import math
from pathlib import Path
import unittest

import gymnasium as gym
from gymnasium.utils.env_checker import check_env
import numpy as np

import kairo_gym
from kairo_gym.env import KairoEnv, SECTOR_INDICES, integrate
from kairo_gym.escenarios import crear_escenario


def scene(x=0., y=0., yaw=0., goal=(0.8, 0.)):
    data = crear_escenario(42, 1)
    data['robot'].update(x=x, y=y, yaw_rad=yaw)
    data['meta'] = {'x': goal[0], 'y': goal[1]}
    for o, p in zip(data['obstaculos'], [(-.65, 0.), (-.6, -.6), (.6, -.6), (-.6, .6), (.6, .6), (0., -.7)]):
        o['x'], o['y'] = p
    return data


class TestEnv(unittest.TestCase):
    def make(self, **kwargs):
        return KairoEnv(sigma_dist=0., sigma_pos=0., sigma_yaw=0., **kwargs)

    def test_gymnasium_contract(self):
        env = gym.make('KairoNavigation-v0', render_mode='rgb_array',
                       sigma_dist=0., sigma_pos=0., sigma_yaw=0.)
        check_env(env.unwrapped)
        env.close()
        env = gym.make('KairoNavigation-v0')
        obs, _ = env.reset(seed=42)
        self.assertTrue(env.observation_space.contains(obs))
        self.assertEqual(env.action_space.n, 5)
        env.close()

    def test_exactly_fifteen_rays_per_sector(self):
        self.assertEqual([len(idx) for idx in SECTOR_INDICES], [15]*5)

    def test_analytic_kinematics(self):
        np.testing.assert_allclose(integrate((0, 0, 0), .15, 0), (.03, 0, 0))
        for omega in (.5, -.5, 1.2, -1.2):
            p = integrate((0, 0, 0), .05, omega)
            self.assertAlmostEqual(p[0], .05/omega*math.sin(omega*.2))
            self.assertAlmostEqual(p[1], .05/omega*(1-math.cos(omega*.2)))
            self.assertAlmostEqual(p[2], omega*.2)

    def test_progress_reward_is_positive(self):
        env = self.make()
        env.reset(seed=42, options={'escenario': scene()})
        obs, reward, terminated, truncated, info = env.step(0)
        self.assertAlmostEqual(reward, .55, places=10)
        self.assertFalse(terminated or truncated)
        self.assertAlmostEqual(info['pose_real'][0], .03)
        self.assertAlmostEqual(float(obs[5]), .77/2.83, places=6)

    def test_goal_and_collision_terminate(self):
        env = self.make()
        env.reset(seed=42, options={'escenario': scene(goal=(.16, 0.))})
        _, reward, terminal, truncated, info = env.step(0)
        self.assertTrue(terminal)
        self.assertFalse(truncated)
        self.assertEqual(info['resultado'], 'meta')
        self.assertAlmostEqual(reward, 100.55)
        env.reset(seed=42, options={'escenario': scene(x=.85, goal=(0., .7))})
        _, _, terminal, truncated, info = env.step(0)
        self.assertTrue(terminal)
        self.assertFalse(truncated)
        self.assertEqual(info['resultado'], 'colision')
        self.assertLess(info['min_centro_m'], .13)
        self.assertEqual(info['recompensa_componentes']['terminal'], -150)

    def test_timeout_is_truncation_not_terminal(self):
        env = self.make()
        env.reset(seed=42, options={'escenario': scene(goal=(.7, .7))})
        for _ in range(300):
            _, _, terminated, truncated, info = env.step(2)
        self.assertFalse(terminated)
        self.assertTrue(truncated)
        self.assertEqual(info['tiempo_simulado_s'], 60)
        self.assertEqual(info['resultado'], 'tiempo_agotado')
        with self.assertRaises(RuntimeError):
            env.step(0)

    def test_noise_and_reset_reproducible(self):
        env = KairoEnv()
        first, first_info = env.reset(seed=123, options={'episodio': 2})
        transition = env.step(1)
        again, again_info = env.reset(seed=123, options={'episodio': 2})
        np.testing.assert_array_equal(first, again)
        self.assertEqual(first_info, again_info)
        repeated = env.step(1)
        np.testing.assert_array_equal(transition[0], repeated[0])
        self.assertEqual(transition[1:], repeated[1:])

    def test_invalid_actions_and_scenarios(self):
        env = self.make()
        with self.assertRaises(RuntimeError):
            env.step(0)
        env.reset(seed=42)
        for action in (-1, 5, .5, True):
            with self.subTest(action=action), self.assertRaises(ValueError):
                env.step(action)
        data = scene(x=.99)
        with self.assertRaises(ValueError):
            env.reset(options={'escenario': data})
        with self.assertRaises(ValueError):
            env.reset(options={'escenario': scene(), 'episodio': 1})

    def test_no_noise_ranges_and_observation_bounds(self):
        env = self.make()
        obs, info = env.reset(seed=42, options={'escenario': scene()})
        self.assertAlmostEqual(info['distancias_sin_ruido_m'][2], 1.032, places=8)
        np.testing.assert_allclose(obs[:5]*2, info['distancias_sin_ruido_m'], atol=1e-7)
        noisy = KairoEnv(sigma_dist=3., sigma_pos=2., sigma_yaw=3.)
        obs, _ = noisy.reset(seed=42)
        self.assertTrue(noisy.observation_space.contains(obs))

    def test_caller_cannot_mutate_environment_scenario(self):
        data = scene()
        original = deepcopy(data)
        env = self.make()
        _, info = env.reset(seed=42, options={'escenario': data})
        data['meta']['x'] = -1
        info['escenario']['robot']['x'] = -1
        self.assertEqual(env.scenario, original)

    def test_portable_generator_matches_ros_generator(self):
        source = Path(__file__).resolve().parents[2] / 'ros2_ws/src/kairo_control/kairo_control/escenarios.py'
        if not source.exists():
            self.skipTest('Copia portable fuera del repositorio ROS')
        spec = importlib.util.spec_from_file_location('generador_ros', source)
        original = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(original)
        for seed in (0, 42, 999):
            for episode in range(4):
                self.assertEqual(crear_escenario(seed, episode), original.crear_escenario(seed, episode))


if __name__ == '__main__':
    unittest.main()
