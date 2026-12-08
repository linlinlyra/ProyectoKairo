import unittest
import numpy as np
from modelo_angular_limitado import predict


class TestModeloLimitado(unittest.TestCase):
    def test_rampa_y_velocidad_constante(self):
        for sign in (-1, 1):
            t = np.array([0., .5, 1., 2.])
            y = predict(t, [{'tiempo_s': 0., 'w': float(sign)}], 1., 1.)
            np.testing.assert_allclose(y, sign*np.array([0., .125, .5, 1.5]), atol=1e-10)

    def test_inversion_frena_antes_de_acelerar(self):
        commands = [{'tiempo_s': 0., 'w': 1.}, {'tiempo_s': 1., 'w': -1.}]
        # A t=1: yaw=.5 y omega=1. Frenado a 2 rad/s² hasta t=1.5.
        # Después acelera a -1 rad/s²: yaw(2)=.5+.25-.125=.625.
        self.assertAlmostEqual(float(predict([2.], commands, 1., 2., dt_max=.005)[0]), .625, places=8)

    def test_vectorizacion_equivale_a_predicciones_separadas(self):
        t = np.linspace(0., 2., 21)
        cmd = [{'tiempo_s': 0., 'w': 1.2}, {'tiempo_s': .8, 'w': -1.2}]
        batch = predict(t, cmd, [1., .8], [.5, 1.5], [.0, .1])
        for i, (a,b,d) in enumerate(((1.,.5,0.),(.8,1.5,.1))):
            np.testing.assert_allclose(batch[:, i], predict(t, cmd, a, b, d), atol=1e-12)


if __name__ == '__main__':
    unittest.main()
