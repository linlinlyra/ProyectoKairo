import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import torch
from kairo_gym.dqn import DQNAgent
from kairo_gym.train_gazebo_validated import best_validation, validate


class FakeEnv:
    def __init__(self,path):
        self.output = path
        self.resets = 0
    def reset(self,seed=None,options=None):
        self.resets += 1
        self.episode = options['episodio']
        return np.array([.5]*6+[0.],dtype=np.float32), {}
    def step(self,action):
        return np.array([.5]*6+[0.],dtype=np.float32),100.,True,False,{
            'pasos':1,'resultado':'meta','scan_ns':self.episode*200000000,
            'distancia_meta_m':.1,'min_centro_m':.5,'ejecucion_id':f'test_{self.episode}',
            'tiempo_simulado_s':.2}


class TestSeleccion(unittest.TestCase):
    def test_empate_conserva_anterior_y_mayor_numero_de_metas_gana(self):
        records = [{'episodio_entrenamiento':0,'metas':1}, {'episodio_entrenamiento':5,'metas':1}]
        self.assertEqual(best_validation(records)['episodio_entrenamiento'],0)
        records.append({'episodio_entrenamiento':10,'metas':2})
        self.assertEqual(best_validation(records)['episodio_entrenamiento'],10)
        with self.assertRaises(ValueError):
            best_validation(records+[records[-1]])

    def test_validacion_no_aprende_ni_repite_resultados_y_verifica_pesos(self):
        torch.set_num_threads(1)
        agent = DQNAgent()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            env = FakeEnv(root/'train')
            rng = json.dumps(agent.rng.bit_generator.state,sort_keys=True)
            record = validate(agent,env,root,0,{},1000)
            self.assertEqual(record['metas'],3)
            self.assertEqual(agent.replay.size,0)
            self.assertEqual(agent.updates,0)
            self.assertEqual(json.dumps(agent.rng.bit_generator.state,sort_keys=True),rng)
            validate(agent,env,root,0,{},1000)
            self.assertEqual(env.resets,3)
            with torch.no_grad():
                agent.online.layers[0].weight[0,0] += 1.
            with self.assertRaises(AssertionError):
                validate(agent,env,root,0,{},1000)


if __name__ == '__main__':
    unittest.main()
