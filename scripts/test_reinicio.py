import math
import unittest
from analizar_reinicio import movement


class ReposoTest(unittest.TestCase):
    def test_teletransporte_no_es_velocidad_residual(self):
        samples = [{'ns': 0, 'x': 0., 'y': 0., 'yaw': 0.}]
        samples += [{'ns': i*50_000_000, 'x': -.42, 'y': .39, 'yaw': -1.59}
                    for i in range(1, 7)]
        result = movement(samples, {'x': -.42, 'y': .39, 'yaw_rad': -1.59})
        self.assertAlmostEqual(result['duracion_s'], .25)
        self.assertEqual(result['v_media_neta_m_s'], 0)
        self.assertEqual(result['w_media_neta_rad_s'], 0)

    def test_no_aprueba_ventana_corta_tras_teletransporte(self):
        samples = [{'ns': 0, 'x': 0., 'y': 0., 'yaw': 0.}]
        samples += [{'ns': i*50_000_000, 'x': .5, 'y': 0., 'yaw': 0.} for i in range(1, 5)]
        with self.assertRaises(ValueError):
            movement(samples, {'x': .5, 'y': 0., 'yaw_rad': 0.})

    def test_conserva_movimiento_real_y_cruce_de_pi(self):
        samples = [{'ns': i*50_000_000, 'x': i*.0001, 'y': 0.,
                    'yaw': math.atan2(math.sin(3.14+i*.001), math.cos(3.14+i*.001))}
                   for i in range(7)]
        result = movement(samples, {'x': 0., 'y': 0., 'yaw_rad': 3.14})
        self.assertAlmostEqual(result['v_media_neta_m_s'], .002)
        self.assertAlmostEqual(result['w_media_neta_rad_s'], .02)


if __name__ == '__main__':
    unittest.main()
