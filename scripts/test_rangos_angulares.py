import unittest
import numpy as np
from ajustar_rangos_angulares import sample_member


class TestMuestreo(unittest.TestCase):
    def test_solo_muestrea_tripletes_observados_y_es_reproducible(self):
        members = [{'parametros': {'acceleration': .5, 'braking': 1., 'delay': .1}},
                   {'parametros': {'acceleration': 1.5, 'braking': .4, 'delay': .0}}]
        a, b = np.random.default_rng(42), np.random.default_rng(42)
        samples = [sample_member(members, a) for _ in range(40)]
        self.assertEqual(samples, [sample_member(members, b) for _ in range(40)])
        self.assertTrue(all(s in [m['parametros'] for m in members] for s in samples))
        samples[0]['acceleration'] = 9.
        self.assertNotEqual(members[0]['parametros']['acceleration'], 9.)
        self.assertNotEqual(members[1]['parametros']['acceleration'], 9.)


if __name__ == '__main__':
    unittest.main()
