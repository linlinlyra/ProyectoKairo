import unittest
import numpy as np
from analizar_frenado import angular_speed, sustained_time


class TestFrenado(unittest.TestCase):
    def test_punto_aislado_sin_velocidad_y_sin_umbral_inventado(self):
        t = np.array([0., .4, .45, .5, .6])
        speed = angular_speed(t, t)
        self.assertTrue(np.isnan(speed[0]))
        np.testing.assert_allclose(speed[1:], 1., atol=1e-12)
        self.assertIsNone(sustained_time(t, np.full_like(t, np.nan), 0., lambda x: abs(x) <= .1))

    def test_derivada_de_yaw_lineal_y_cruce_sostenido(self):
        t = np.linspace(0., 3., 61)
        np.testing.assert_allclose(angular_speed(t, -.7*t+2.), -.7, atol=1e-12)
        self.assertIsNone(sustained_time(t, np.ones_like(t), 1., lambda w: abs(w) <= .1))
        w = np.where(t < 1.5, .5, -.5)
        self.assertAlmostEqual(sustained_time(t, w, 1., lambda x: x <= -.1), .5)

    def test_un_cruce_aislado_no_confirma_inversion(self):
        t = np.linspace(0., 3., 61)
        w = np.ones_like(t)
        w[30] = -1
        self.assertIsNone(sustained_time(t, w, 1., lambda x: x < 0))


if __name__ == '__main__':
    unittest.main()
