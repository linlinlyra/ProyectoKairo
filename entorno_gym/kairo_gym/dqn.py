"""DQN clásico: replay uniforme, red objetivo y pérdida Huber."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from .policy import ACTION_TABLE, STATE_ORDER


@dataclass
class DQNConfig:
    seed: int = 42
    gamma: float = .99
    learning_rate: float = .001
    batch_size: int = 64
    replay_capacity: int = 20_000
    target_interval: int = 500
    epsilon_decay: float = .995
    epsilon_min: float = .05
    gradient_clip: float = 10.


def epsilon_after(episodes, config):
    return max(config.epsilon_min, config.epsilon_decay ** episodes)


class QNetwork(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(7, 64), nn.ReLU(), nn.Linear(64, 64),
                                    nn.ReLU(), nn.Linear(64, 5))

    def forward(self, x):
        return self.layers(x)


class ReplayBuffer:
    def __init__(self, capacity, seed):
        self.capacity, self.size, self.position = capacity, 0, 0
        self.states = np.zeros((capacity, 7), dtype=np.float32)
        self.next_states = np.zeros_like(self.states)
        self.actions = np.zeros(capacity, dtype=np.int64)
        self.rewards = np.zeros(capacity, dtype=np.float32)
        self.terminals = np.zeros(capacity, dtype=np.bool_)
        self.rng = np.random.default_rng(seed)

    def add(self, state, action, reward, next_state, terminated):
        i = self.position
        self.states[i], self.next_states[i] = state, next_state
        self.actions[i], self.rewards[i], self.terminals[i] = action, reward, terminated
        self.position = (i+1) % self.capacity
        self.size = min(self.size+1, self.capacity)

    def sample(self, count, device):
        indices = self.rng.choice(self.size, count, replace=False)
        return tuple(torch.as_tensor(array[indices], device=device)
                     for array in (self.states, self.actions, self.rewards, self.next_states, self.terminals))

    def state_dict(self):
        return {'size': self.size, 'position': self.position,
                'rng': self.rng.bit_generator.state,
                'arrays': {name: torch.from_numpy(getattr(self, name)[:self.size].copy())
                           for name in ('states', 'next_states', 'actions', 'rewards', 'terminals')}}

    def load_state_dict(self, data):
        self.size, self.position = data['size'], data['position']
        if not 0 <= self.size <= self.capacity or not 0 <= self.position < self.capacity:
            raise ValueError('Estado del replay inválido')
        for name, values in data['arrays'].items():
            getattr(self, name)[:self.size] = values.cpu().numpy()
        self.rng.bit_generator.state = data['rng']


def bellman_targets(rewards, terminated, next_q, gamma):
    # Los límites de tiempo se guardan con terminated=False: sí hay bootstrap.
    return rewards + gamma * (~terminated).float() * next_q


class DQNAgent:
    def __init__(self, config=None, device='cpu'):
        self.config = config or DQNConfig()
        self.device = torch.device(device)
        torch.manual_seed(self.config.seed)
        self.online = QNetwork().to(self.device)
        self.target = QNetwork().to(self.device)
        self.target.load_state_dict(self.online.state_dict())
        self.target.eval()
        self.optimizer = torch.optim.Adam(self.online.parameters(), lr=self.config.learning_rate)
        self.loss_fn = nn.SmoothL1Loss()
        self.replay = ReplayBuffer(self.config.replay_capacity, self.config.seed+1)
        self.rng = np.random.default_rng(self.config.seed+2)
        self.total_steps, self.updates = 0, 0

    def act(self, observation, epsilon):
        if self.rng.random() < epsilon:
            return int(self.rng.integers(5))
        with torch.no_grad():
            values = self.online(torch.as_tensor(observation, dtype=torch.float32, device=self.device))
        return int(values.argmax().item())

    def observe(self, state, action, reward, next_state, terminated):
        self.replay.add(state, action, reward, next_state, terminated)
        self.total_steps += 1
        loss_value = None
        if self.replay.size >= self.config.batch_size:
            states, actions, rewards, next_states, terminals = self.replay.sample(self.config.batch_size, self.device)
            predicted = self.online(states).gather(1, actions[:, None]).squeeze(1)
            with torch.no_grad():
                next_q = self.target(next_states).max(dim=1).values
                expected = bellman_targets(rewards, terminals, next_q, self.config.gamma)
            loss = self.loss_fn(predicted, expected)
            if not torch.isfinite(loss):
                raise RuntimeError('Pérdida no finita; entrenamiento detenido')
            self.optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(self.online.parameters(), self.config.gradient_clip)
            self.optimizer.step()
            self.updates += 1
            loss_value = float(loss.item())
        if self.total_steps % self.config.target_interval == 0:
            self.target.load_state_dict(self.online.state_dict())
        return loss_value

    def export(self, path, episode, **metadata):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        arrays = {}
        for i, layer in enumerate((self.online.layers[0], self.online.layers[2], self.online.layers[4]), 1):
            arrays[f'w{i}'] = layer.weight.detach().cpu().numpy()
            arrays[f'b{i}'] = layer.bias.detach().cpu().numpy()
        meta = {'format_version': 1, 'architecture': [7, 64, 64, 5], 'parameters': 4997,
                'state_order': STATE_ORDER, 'actions': ACTION_TABLE, 'dt': .2,
                'episode': episode, 'training_seed': self.config.seed, **metadata}
        tmp = path.with_name(path.name+'.tmp')
        with tmp.open('wb') as stream:
            np.savez_compressed(stream, **arrays, metadata=np.array(json.dumps(meta)))
        tmp.replace(path)

    def checkpoint(self, path, completed, history, validation, best_score, noise):
        path = Path(path)
        tmp = path.with_name(path.name+'.tmp')
        torch.save({'format_version': 1, 'config': asdict(self.config),
                    'online': self.online.state_dict(), 'target': self.target.state_dict(),
                    'optimizer': self.optimizer.state_dict(), 'replay': self.replay.state_dict(),
                    'action_rng': self.rng.bit_generator.state, 'torch_rng': torch.get_rng_state(),
                    'total_steps': self.total_steps, 'updates': self.updates, 'completed': completed,
                    'history': history, 'validation': validation, 'best_score': list(best_score),
                    'noise': noise, 'torch_version': str(torch.__version__)}, tmp)
        tmp.replace(path)

    @classmethod
    def restore(cls, path, device='cpu'):
        data = torch.load(path, map_location='cpu', weights_only=True)
        if data['format_version'] != 1:
            raise ValueError('Checkpoint incompatible')
        agent = cls(DQNConfig(**data['config']), device)
        agent.online.load_state_dict(data['online'])
        agent.target.load_state_dict(data['target'])
        agent.optimizer.load_state_dict(data['optimizer'])
        agent.replay.load_state_dict(data['replay'])
        agent.rng.bit_generator.state = data['action_rng']
        torch.set_rng_state(data['torch_rng'])
        agent.total_steps, agent.updates = data['total_steps'], data['updates']
        return agent, data
