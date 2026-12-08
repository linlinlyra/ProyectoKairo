import unittest
import numpy as np
from validar_transiciones import predict, ideal
from ajustar_respuesta_angular import response


class TestTransiciones(unittest.TestCase):
    def test_paso_coincide_con_solucion_analitica(self):
        p = dict(tau_s=.4, retardo_s=.1, ganancia=.9)
        t = np.linspace(0, 3, 61)
        for w in (1.2, -1.2):
            commands = [{'tiempo_s': 0., 'w': w}]
            np.testing.assert_allclose(predict(t, commands, dict(cerrado_izquierda=p, cerrado_derecha=p)), w*.9*response(t, .4, .1), atol=1e-12)

    def test_cambio_de_sentido_conserva_velocidad(self):
        p = dict(tau_s=1., retardo_s=0., ganancia=1.)
        commands = [{'tiempo_s': 0., 'w': 1.}, {'tiempo_s': 1., 'w': -1.}]
        t = np.array([1., 1.000001, 2.])
        y = predict(t, commands, dict(cerrado_izquierda=p, cerrado_derecha=p))
        self.assertAlmostEqual((y[1]-y[0])/1e-6, 1-np.exp(-1), places=5)
        np.testing.assert_allclose(ideal(t, commands), [1., .999999, 0.], atol=1e-12)


if __name__ == '__main__':
    unittest.main()
