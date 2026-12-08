import unittest
import numpy as np
from ajustar_respuesta_angular import fit, predict, response


class TestIdentificacion(unittest.TestCase):
    def test_recupera_dinamica_conocida_en_ambos_sentidos(self):
        t = np.linspace(0., 3., 61)
        for w in (1.2, -1.2):
            trace = {'t': t, 'w': w, 'y': w*.9*response(t, .4, .1)}
            parameters = fit([trace])
            self.assertAlmostEqual(parameters['tau_s'], .4, delta=.015)
            self.assertAlmostEqual(parameters['retardo_s'], .1, delta=.015)
            self.assertAlmostEqual(parameters['ganancia'], .9, delta=.01)
            self.assertLess(float(np.max(np.abs(predict(trace, parameters)-trace['y']))), .001)


if __name__ == '__main__':
    unittest.main()
