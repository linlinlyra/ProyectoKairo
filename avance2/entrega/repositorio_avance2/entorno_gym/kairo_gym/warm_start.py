"""Inicializa pesos DQN desde NPZ; optimizador y replay permanecen nuevos."""
import torch
from .policy import NumpyPolicy


def warm_start(agent, path):
    if agent.total_steps or agent.updates or agent.replay.size:
        raise ValueError('Inicializar solo un agente nuevo, con optimizador y replay vacíos')
    policy = NumpyPolicy(path)
    with torch.no_grad():
        for index, layer in enumerate((agent.online.layers[0], agent.online.layers[2], agent.online.layers[4]), 1):
            layer.weight.copy_(torch.as_tensor(policy.arrays[f'w{index}'], device=agent.device))
            layer.bias.copy_(torch.as_tensor(policy.arrays[f'b{index}'], device=agent.device))
    agent.target.load_state_dict(agent.online.state_dict())
    return policy.metadata
