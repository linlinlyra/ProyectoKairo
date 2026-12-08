import math
import unittest
from types import SimpleNamespace

from kairo_control.estado import Estado, construir_estado, pose_mundo, validar_escenario


class TestEstado(unittest.TestCase):
    def test_ablacion_mundo_no_aplica_transformacion_de_ruedas(self):
        pose = (0.4, -0.2, 0.7)
        config = {'odom_en_mundo': {'x': 0.8, 'y': 0.3, 'yaw_rad': 1.2}}
        node = SimpleNamespace(fuente_pose='mundo_idealizado', config=config)
        self.assertEqual(Estado.localizar(node, pose), pose)
        node.fuente_pose = 'ruedas'
        self.assertEqual(Estado.localizar(node, pose), pose_mundo(pose, config['odom_en_mundo']))

    def test_mundo_filtra_entidades_y_marco(self):
        from tf2_msgs.msg import TFMessage
        from geometry_msgs.msg import TransformStamped
        accepted = []
        node = SimpleNamespace(recibir_odom=accepted.append)
        msg = TFMessage()
        for frame, name in [('arena_2x2', 'obstaculo_1'), ('otro', 'Kairo'), ('arena_2x2', 'Kairo')]:
            transform = TransformStamped()
            transform.header.frame_id, transform.child_frame_id = frame, name
            transform.transform.translation.x = 0.4
            transform.transform.rotation.w = 1.0
            msg.transforms.append(transform)
        Estado.recibir_mundo(node, msg)
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0].header.frame_id, 'arena_2x2')
        self.assertEqual(accepted[0].pose.pose.position.x, 0.4)

    def test_normalizacion_y_meta_frontal(self):
        state = construir_estado([0, 0.5, 1, 1.5, 2], (-0.75, 0, 0), {'x': 0, 'y': 0})
        self.assertEqual(state[:5], [0, 0.25, 0.5, 0.75, 1])
        self.assertAlmostEqual(state[5], 0.75 / 2.83)
        self.assertAlmostEqual(state[6], 0)

    def test_angulos_izquierda_derecha_y_cruce_pi(self):
        for goal, yaw, expected in [
            ({'x': 0, 'y': 1}, 0, 0.5),
            ({'x': 0, 'y': -1}, 0, -0.5),
            ({'x': -1, 'y': 0}, -math.pi + 0.1, -0.1/math.pi),
            ({'x': -1, 'y': 0}, math.pi - 0.1, 0.1/math.pi),
        ]:
            with self.subTest(goal=goal, yaw=yaw):
                self.assertAlmostEqual(construir_estado([2]*5, (0, 0, yaw), goal)[6], expected)

    def test_transformacion_rotada_no_solo_trasladada(self):
        pose = pose_mundo((1, 0, math.pi/2), {'x': 0.2, 'y': -0.4, 'yaw_rad': math.pi/2})
        self.assertAlmostEqual(pose[0], 0.2)
        self.assertAlmostEqual(pose[1], 0.6)
        self.assertAlmostEqual(abs(pose[2]), math.pi)

    def test_meta_alcanzada(self):
        state = construir_estado([2]*5, (0.5, 0.5, 2), {'x': 0.5, 'y': 0.5})
        self.assertEqual(state[5:], [0, 0])

    def test_distancia_acotada(self):
        self.assertEqual(construir_estado([2]*5, (-10, 0, 0), {'x': 1, 'y': 0})[5], 1)

    def test_entradas_invalidas(self):
        for ranges in ([2]*4, [2]*4+[math.nan], [2]*4+[-0.1], [2]*4+[2.1]):
            with self.subTest(ranges=ranges), self.assertRaises(ValueError):
                construir_estado(ranges, (0, 0, 0), {'x': 0, 'y': 0})

    def test_configuracion_exige_marco_explicito(self):
        with self.assertRaises(KeyError):
            validar_escenario({'meta': {'x': 0, 'y': 0}})
        for x in (math.nan, math.inf, True, 1.1):
            with self.subTest(x=x), self.assertRaises(ValueError):
                validar_escenario({'meta': {'x': x, 'y': 0},
                                   'odom_en_mundo': {'x': 0, 'y': 0, 'yaw_rad': 0, 'frame_id': 'odom'}})


if __name__ == '__main__':
    unittest.main()
