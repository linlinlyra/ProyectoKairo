import math
import unittest

from kairo_control.escenarios import crear_escenario, camino_libre, INFLADO, LIM_ROBOT
from kairo_control.estado import pose_mundo, validar_escenario
from kairo_control.gestor_episodios import origen_odom


class TestEpisodios(unittest.TestCase):
    def test_misma_semilla_independiente_del_orden(self):
        first = crear_escenario(42, 1)
        second = crear_escenario(42, 2)
        self.assertEqual(first, crear_escenario(42, 1))
        self.assertNotEqual(first['obstaculos'], second['obstaculos'])
        # Compatibilidad con el escenario guardado por el gestor de Windows.
        self.assertEqual(second['robot']['x'], 0.795)
        self.assertEqual(second['meta'], {'x': -0.479, 'y': 0.322})

    def test_escenarios_con_separacion_y_camino(self):
        for seed in (0, 42, 999):
            for episode in range(4):
                with self.subTest(seed=seed, episode=episode):
                    data = crear_escenario(seed, episode)
                    obs = [(o['x'], o['y']) for o in data['obstaculos']]
                    self.assertEqual(len(obs), 6)
                    robot, meta = data['robot'], data['meta']
                    start, goal = (robot['x'], robot['y']), (meta['x'], meta['y'])
                    for point in (start, goal):
                        self.assertTrue(all(abs(v) <= LIM_ROBOT for v in point))
                        self.assertTrue(all(math.dist(point, p) > INFLADO for p in obs))
                    self.assertTrue(camino_libre(obs, start, goal))

    def test_referencia_odom_no_cero_y_rotada(self):
        world = (-0.6, 0.2, -2.5)
        odom = (0.3, -0.8, 2.8)
        reference = origen_odom(world, odom)
        obtained = pose_mundo(odom, reference)
        for actual, expected in zip(obtained, world):
            self.assertAlmostEqual(actual, expected)

    def test_no_publicar_durante_reset(self):
        for data in ({'estado': 'reiniciando'}, {'estado': 'error'}, None, []):
            with self.subTest(data=data), self.assertRaises(ValueError):
                validar_escenario(data)


if __name__ == '__main__':
    unittest.main()
