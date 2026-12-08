import math
import unittest
from sensor_msgs.msg import LaserScan
from kairo_control.monitor_episodios import filtrar_retornos_aislados,minimo_centro


class TestScanAislado(unittest.TestCase):
    def scan(self):
        s=LaserScan();s.angle_min=0.;s.angle_increment=math.pi/180;s.range_min=.01;s.range_max=3.5;s.ranges=[.33]*360
        return s

    def test_anomalia_observada_no_produce_falsa_colision(self):
        s=self.scan();s.ranges[45]=.149
        self.assertLess(minimo_centro(s)[0],.13)
        self.assertGreater(minimo_centro(s,filtrar_aislados=True)[0],.25)
        self.assertAlmostEqual(minimo_centro(s,filtrar_aislados=True)[1],.149,places=5)

    def test_obstaculo_cercano_con_varios_rayos_se_conserva(self):
        s=self.scan()
        for i in range(5,15):s.ranges[i]=.11
        self.assertLess(minimo_centro(s,filtrar_aislados=True)[0],.13)

    def test_dos_rayos_adyacentes_y_cierre_circular_se_conservan(self):
        s=self.scan();s.ranges[0]=.1;s.ranges[-1]=.1
        self.assertAlmostEqual(filtrar_retornos_aislados(s)[0],.1)
        s.ranges[-1]=.33
        self.assertAlmostEqual(filtrar_retornos_aislados(s)[0],.33,places=5)

    def test_vecino_invalido_no_descarta_retornos_cercanos(self):
        s=self.scan();s.ranges[45]=.1;s.ranges[44]=float('nan')
        self.assertAlmostEqual(filtrar_retornos_aislados(s)[45],.1)
