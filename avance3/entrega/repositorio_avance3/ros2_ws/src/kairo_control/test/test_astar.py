import unittest
from kairo_control.agente_astar import validar_respuesta


class TestAStar(unittest.TestCase):
    def test_respuesta_valida(self):
        self.assertEqual(validar_respuesta({'id': 'a', 'ejecucion_id': 'u', 'v': .12,
            'w': -1.2, 'tiempo_control_ms': 2.}, {'id': 'a', 'ejecucion_id': 'u'}), (.12, -1.2, 2.))

    def test_rechaza_respuesta_de_otro_episodio(self):
        for changed in ({'id': 'b'}, {'ejecucion_id': 'otro'}):
            with self.assertRaises(ValueError):
                validar_respuesta({'id': 'a', 'ejecucion_id': 'u', 'v': .12,
                    'w': 1., 'tiempo_control_ms': 2., **changed}, {'id': 'a', 'ejecucion_id': 'u'})

    def test_rechaza_orden_no_finita_o_fuera_de_limites(self):
        for changed in ({'v': .3}, {'w': 1.3}, {'v': float('nan')}, {'tiempo_control_ms': -1}):
            with self.assertRaises(ValueError):
                validar_respuesta({'id': 'a', 'ejecucion_id': 'u', 'v': .12,
                    'w': 1., 'tiempo_control_ms': 2., **changed}, {'id': 'a', 'ejecucion_id': 'u'})
