import unittest
from informe_comparacion_politicas import pair_results


class TestPareados(unittest.TestCase):
    def row(self, episode, outcome):
        return {'episodio': episode, 'resultado': outcome, 'tiempo_simulado_s': 1.}

    def test_empareja_por_id_y_no_por_orden(self):
        a = [self.row(1,'meta'),self.row(2,'colision'),self.row(3,'meta')]
        b = [self.row(3,'colision'),self.row(2,'meta'),self.row(1,'meta')]
        pairs, counts = pair_results(a,b)
        self.assertEqual([p['episodio'] for p in pairs], [1,2,3])
        self.assertEqual(counts, {'ambas_meta':1,'solo_original_meta':1,'solo_candidata_meta':1,'ninguna_meta':0})

    def test_rechaza_duplicados_y_muestras_distintas(self):
        with self.assertRaises(ValueError):
            pair_results([self.row(1,'meta')], [self.row(2,'meta')])
        with self.assertRaises(ValueError):
            pair_results([self.row(1,'meta'),self.row(1,'meta')], [self.row(1,'meta')])


if __name__ == '__main__':
    unittest.main()
