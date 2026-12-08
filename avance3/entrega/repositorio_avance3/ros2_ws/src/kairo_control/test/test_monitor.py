import math
import unittest
from types import SimpleNamespace

from sensor_msgs.msg import LaserScan
from kairo_control.monitor_episodios import condicion_final, minimo_centro, MonitorEpisodios


def barrido():
    scan = LaserScan()
    scan.angle_min = 0.0
    scan.angle_increment = 2 * math.pi / 360
    scan.range_min, scan.range_max = 0.01, 3.5
    scan.ranges = [2.0] * 360
    return scan


class TestMonitor(unittest.TestCase):
    def test_pose_asincrona_no_interrumpe_episodio_con_datos_recientes(self):
        finished = []
        node = SimpleNamespace(config={'inicio_sim_ns': 0}, sim_ns=2_000_000_000,
            previous_sim=1_990_000_000, start_ns=0, last_sample_ns=1_980_000_000,
            max_edad=1., muestra=lambda: None, finalizar=finished.append)
        MonitorEpisodios.evaluar(node)
        self.assertEqual(finished, [])
        node.sim_ns = 3_100_000_000
        MonitorEpisodios.evaluar(node)
        self.assertEqual(finished, ['datos_no_disponibles'])

    def test_meta_usa_pose_real_aunque_odom_indique_llegada(self):
        node = SimpleNamespace(scan=(1_000_000_000, .4, .4), sim_ns=1_020_000_000,
            max_edad=1., odom=[(1_000_000_000, (0., 0., 0.), 'odom')],
            world=[(1_000_000_000, (.8, 0., 0.))],
            config={'inicio_sim_ns': 0, 'meta': {'x': 0., 'y': 0.},
                    'odom_en_mundo': {'frame_id': 'odom', 'x': 0., 'y': 0., 'yaw_rad': 0.}})
        sample = MonitorEpisodios.muestra(node)
        self.assertAlmostEqual(sample[0], .8)
        self.assertIsNone(condicion_final(sample[0], sample[1], 10))
        node.world = []
        self.assertIsNone(MonitorEpisodios.muestra(node))

    def test_criterios_y_prioridad(self):
        self.assertEqual(condicion_final(0.14, 1.0, 3), 'meta')
        self.assertEqual(condicion_final(1.0, 0.12, 3), 'colision')
        self.assertEqual(condicion_final(1.0, 1.0, 300), 'tiempo_agotado')
        self.assertEqual(condicion_final(0.01, 0.01, 300), 'colision')
        self.assertEqual(condicion_final(0.01, 1.0, 300), 'meta')
        self.assertIsNone(condicion_final(0.15, 0.13, 299))

    def test_colision_desde_centro_no_desde_lidar(self):
        scan = barrido()
        scan.ranges[0] = 0.15
        center, raw = minimo_centro(scan)
        self.assertAlmostEqual(raw, 0.15, places=6)
        self.assertAlmostEqual(center, 0.118, places=6)
        self.assertEqual(condicion_final(1.0, center, 0), 'colision')

    def test_no_falsa_colision_por_medicion_trasera(self):
        scan = barrido()
        scan.ranges[180] = 0.11
        center, raw = minimo_centro(scan)
        self.assertAlmostEqual(center, 0.142, places=6)
        self.assertIsNone(condicion_final(1, center, 0))

    def test_escaneo_completo_incluye_atras(self):
        scan = barrido()
        scan.ranges[180] = 0.09
        center, _ = minimo_centro(scan)
        self.assertAlmostEqual(center, 0.122, places=6)
        self.assertEqual(condicion_final(1, center, 0), 'colision')

    def test_descarta_invalidos_y_cobertura_incompleta(self):
        scan = barrido()
        scan.ranges = [math.nan] * 360
        self.assertIsNone(minimo_centro(scan))
        scan.ranges = [math.inf] * 360
        self.assertIsNone(minimo_centro(scan))
        scan.ranges = [1.0] * 90
        self.assertIsNone(minimo_centro(scan))
        scan = barrido()
        scan.ranges[0] = -1.0
        self.assertGreater(minimo_centro(scan)[0], 1.9)


if __name__ == '__main__':
    unittest.main()
