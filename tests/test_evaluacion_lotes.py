from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from metricas_evaluacion import comparar, resumir


def row(episode, outcome='meta', count=10, latency=.1):
    return {'episodio': episode, 'resultado': outcome, 'episodio_valido': True,
            'tiempo_simulado_s': 10., 'longitud_trayectoria_m': 1.,
            'decisiones_con_tiempo': count, 'tiempo_decision_medio_ms': latency,
            'tiempo_decision_max_ms': 2*latency}


class TestLotes(unittest.TestCase):
    def test_weighted_latency(self):
        result = resumir([row(1, count=10, latency=1), row(2, count=30, latency=3)], 2)
        self.assertEqual(result['tiempo_decision_medio_ms'], 2.5)
        self.assertEqual(result['tiempo_decision_max_ms'], 6)

    def test_threshold_requires_complete_sample(self):
        self.assertIsNone(resumir([row(1)], 20)['cumple_umbral_70_pct'])
        result = resumir([row(i, 'meta' if i <= 14 else 'colision') for i in range(1, 21)])
        self.assertEqual(result['tasa_exito'], .7)
        self.assertTrue(result['cumple_umbral_70_pct'])
        self.assertEqual(result['colisiones'], 6)

    def test_invalid_and_duplicate_not_silently_counted(self):
        invalid = row(1)
        invalid['episodio_valido'] = False
        with self.assertRaises(ValueError):
            resumir([invalid])
        with self.assertRaises(ValueError):
            resumir([row(1), row(1)])

    def test_pairing_by_episode_not_order(self):
        gym = {'episodios': [{'episodio': i, 'resultado': 'meta', 'tiempo_simulado_s': 8, 'longitud_m': .8}
                             for i in (2, 1)]}
        result = comparar([row(1), row(2, 'colision')], gym)
        self.assertEqual([r['episodio'] for r in result], [1, 2])
        self.assertEqual(result[1]['gazebo_resultado'], 'colision')
        with self.assertRaises(ValueError):
            comparar([row(3)], gym)

    def test_empty_and_failure_metrics(self):
        self.assertIsNone(resumir([])['tasa_exito'])
        result = resumir([row(1, 'colision'), row(2, 'tiempo_agotado')], 2)
        self.assertEqual(result['tasa_exito'], 0)
        self.assertIsNone(result['tiempo_medio_exitos_s'])
        self.assertFalse(result['cumple_umbral_70_pct'])


if __name__ == '__main__':
    unittest.main()
