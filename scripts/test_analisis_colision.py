import math
import unittest
import numpy as np
from analizar_colision import velocidad_intervalo


class VelocidadTest(unittest.TestCase):
    def test_avance_en_marco_rotado(self):
        t = np.linspace(0, 1, 21)
        v, w = velocidad_intervalo(t, t*0, t*.15, t*0+math.pi/2, .2, .4)
        self.assertAlmostEqual(v, .15)
        self.assertAlmostEqual(w, 0)

    def test_giro_con_cruce_de_pi(self):
        t = np.linspace(0, 1, 21)
        wrapped = np.arctan2(np.sin(3+t*1.2), np.cos(3+t*1.2))
        v, w = velocidad_intervalo(t, t*0, t*0, np.unwrap(wrapped), .1, .3)
        self.assertAlmostEqual(v, 0)
        self.assertAlmostEqual(w, 1.2)

    def test_no_extrapola_fuera_de_cobertura(self):
        t = np.linspace(0, 1, 21)
        self.assertIsNone(velocidad_intervalo(t, t, t, t, -.1, .1))
        self.assertIsNone(velocidad_intervalo(t, t, t, t, .9, 1.1))
        self.assertIsNone(velocidad_intervalo(t, t, t, t, .2, .21))


if __name__ == '__main__':
    unittest.main()
