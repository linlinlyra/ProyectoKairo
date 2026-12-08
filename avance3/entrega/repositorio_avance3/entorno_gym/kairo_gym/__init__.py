from gymnasium.envs.registration import register, registry
from .env import KairoEnv

if 'KairoNavigation-v0' not in registry:
    register(id='KairoNavigation-v0', entry_point='kairo_gym.env:KairoEnv')

__all__ = ['KairoEnv']
