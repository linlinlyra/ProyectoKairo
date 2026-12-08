"""Figura y tabla de los ensayos abiertos, sin alterar los registros originales."""
import csv
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    root = Path(sys.argv[1])
    reports = json.loads((root/'resumen.json').read_text())
    if len(reports) not in (2, 6):
        raise ValueError('Se requiere un lote completo de seis ensayos o dos giros cerrados')
    figure, axes = plt.subplots(2, 3, figsize=(13, 8), constrained_layout=True) if len(reports) == 6 else plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    lines = ['# Ensayos de movimiento en Gazebo', '',
             'DQN y monitor de episodios desactivados. Ensayos independientes,',
             'cada uno con reset y alineación inicial. Zona central sin obstáculos.', '',
             '| Ensayo | v orden (m/s) | rapidez real (m/s) | w orden (rad/s) | w real (rad/s) | Error posición final (m) | Error yaw final (rad) |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for report, ax in zip(reports, axes.flat):
        with (root/report['ensayo']/'muestras.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        def column(key):
            return np.array([float(row[key]) for row in rows])
        t = column('tiempo_s')
        x, y = column('real_x'), column('real_y')
        keep = t >= .5
        speed = float(np.sum(np.hypot(np.diff(x[keep]), np.diff(y[keep])))/(t[keep][-1]-t[keep][0]))
        actual_yaw = np.unwrap(column('real_yaw'))
        odom_yaw = np.unwrap(column('odom_yaw'))
        ax.plot(t, actual_yaw-actual_yaw[0], label='Yaw real')
        ax.plot(t, odom_yaw-odom_yaw[0], '--', label='Yaw odometría')
        if max(np.ptp(actual_yaw), np.ptp(odom_yaw)) < .02:
            ax.set_ylim(-.05, .05)
        ax.set(title=report['ensayo'], xlabel='Tiempo simulado (s)', ylabel='Cambio de yaw (rad)')
        ax.grid(alpha=.3)
        ax.legend(fontsize=8)
        lines.append(f"| {report['ensayo']} | {report['v_orden_m_s']:.3f} | {speed:.4f} | {report['w_orden_rad_s']:.3f} | {report['real_w_rad_s']:.4f} | {report['error_pos_final_m']:.4f} | {report['error_yaw_final_rad']:.4f} |")
    figure.savefig(root/'giros.png', dpi=150)
    plt.close(figure)
    lines += ['', 'La rapidez real se calcula con la longitud de la trayectoria dividida',
              'por tiempo desde 0,5 s para excluir el arranque. Puede incluir vibración.',
              'La velocidad angular es la pendiente de yaw continuo ajustada por mínimos',
              'cuadrados en ese mismo intervalo. Emparejamiento mundo–odom: máximo 30 ms.',
              'No se usan estos ensayos para estimar tasa de éxito de navegación.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
