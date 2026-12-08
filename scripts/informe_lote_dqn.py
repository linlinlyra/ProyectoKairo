"""Informe y figura de un lote completo de evaluación DQN."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from metricas_evaluacion import comparar


def fmt(value, digits=3):
    return f'{value:.{digits}f}' if value is not None else 'No registrado'


def create_report(root):
    root = Path(root)
    data = json.loads((root / 'resumen.json').read_text(encoding='utf-8'))
    gym = json.loads((root / 'evaluacion_gym.json').read_text(encoding='utf-8'))
    summary, rows = data['gazebo'], data['episodios']
    if not summary['muestra_completa']:
        raise ValueError('El lote debe estar completo para generar el informe final')
    snapshot = root / 'politica_evaluada.npz'
    digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
    if digest != data['sha256_politica']:
        raise ValueError('Los pesos ya no coinciden con los evaluados')
    with np.load(snapshot, allow_pickle=False) as archive:
        meta = json.loads(str(archive['metadata'].item()))
    pairs = comparar(rows, gym)
    scan_ages = []
    for row in rows:
        path = Path(row['resultado_path']).parent / 'decisiones.csv'
        with path.open(newline='', encoding='utf-8') as stream:
            scan_ages += [float(r['edad_scan_s']) for r in csv.DictReader(stream)]
    diagnostics = {
        'muestras_monitor': len(scan_ages),
        'edad_scan_media_s': mean(scan_ages) if scan_ages else None,
        'edad_scan_p95_s': float(np.quantile(scan_ages, .95)) if scan_ages else None,
        'edad_scan_max_s': max(scan_ages) if scan_ages else None,
        'pasos_sin_registro': sum(r['pasos_sin_registro'] for r in rows),
    }
    (root / 'diagnostico.json').write_text(json.dumps(diagnostics, indent=2)+'\n', encoding='utf-8')
    gym_rows = gym['episodios']
    gym_success = [r for r in gym_rows if r['resultado'] == 'meta']
    compared = Counter((r['gym_resultado'], r['gazebo_resultado']) for r in pairs)
    discrepancy = data['brecha_exito_puntos_porcentuales']
    outcome_text = ('La muestra alcanza el criterio de éxito de al menos 70 %.'
                    if summary['cumple_umbral_70_pct'] else
                    'La muestra no alcanza el criterio de éxito de al menos 70 %.')
    lines = [
        '# Evaluación del DQN en Gazebo y Gymnasium', '',
        f"Se evaluaron {len(rows)} episodios con semilla geométrica {data['semilla']}, política greedy y los mismos pesos en ambos entornos.",
        f"Gazebo obtuvo {summary['exitos']}/{len(rows)} éxitos ({100*summary['tasa_exito']:.1f} %); Gymnasium obtuvo {sum(r['resultado']=='meta' for r in gym_rows)}/{len(gym_rows)} ({100*gym['tasa_exito']:.1f} %). {outcome_text}", '',
        '## Condiciones', '',
        f"- Política elegida del episodio de entrenamiento {meta.get('episode')}, red 7→64→64→5.",
        f"- SHA-256 de los pesos: `{digest}`.",
        '- Semilla 2027, episodios 1 a 20, sin exploración en ninguna evaluación.',
        '- Arena de 2 x 2 m, seis cilindros, periodo de 0,2 s y máximo de 300 pasos.',
        '- Ruido por defecto: 0,01 m en distancias, 0,005 m en posición y 0,01 rad en yaw observado.',
        '- Cada reset verifica colocación y parada y recalcula la referencia de odometría.',
        '- Los escenarios geométricos son iguales; los generadores de ruido y la dinámica física difieren.', '',
        '## Métricas', '',
        '| Métrica | Gymnasium | Gazebo |', '|---|---:|---:|',
        f"| Éxitos | {sum(r['resultado']=='meta' for r in gym_rows)}/{len(gym_rows)} | {summary['exitos']}/{len(rows)} |",
        f"| Tasa de éxito | {100*gym['tasa_exito']:.1f} % | {100*summary['tasa_exito']:.1f} % |",
        f"| Colisiones por umbral LiDAR | {gym['colisiones']} | {summary['colisiones']} |",
        f"| Tiempo agotado | {gym['tiempos_agotados']} | {summary['tiempos_agotados']} |",
        f"| Tiempo medio de todos los episodios (s) | {fmt(mean(r['tiempo_simulado_s'] for r in gym_rows))} | {fmt(summary['tiempo_medio_s'])} |",
        f"| Longitud media de todos los episodios (m) | {fmt(mean(r['longitud_m'] for r in gym_rows))} | {fmt(summary['longitud_media_m'])} |",
        f"| Tiempo medio de éxitos (s) | {fmt(mean(r['tiempo_simulado_s'] for r in gym_success) if gym_success else None)} | {fmt(summary['tiempo_medio_exitos_s'])} |",
        f"| Longitud media de éxitos (m) | {fmt(mean(r['longitud_m'] for r in gym_success) if gym_success else None)} | {fmt(summary['longitud_media_exitos_m'])} |",
        f"| Inferencia media por decisión (ms) | No registrada | {fmt(summary['tiempo_decision_medio_ms'], 4)} |",
        f"| Inferencia máxima por decisión (ms) | No registrada | {fmt(summary['tiempo_decision_max_ms'], 4)} |", '',
        'La latencia media de Gazebo está ponderada por el número de decisiones de cada episodio. Los tiempos de navegación son simulados. Las longitudes de Gazebo se obtienen de la odometría alineada al mundo.', '',
        '## Correspondencia por episodio', '',
        '| Episodio | Gymnasium | Gazebo | Tiempo Gym (s) | Tiempo Gazebo (s) | Longitud Gym (m) | Longitud Gazebo (m) |',
        '|---:|---|---|---:|---:|---:|---:|',
    ]
    for row in pairs:
        lines.append(f"| {row['episodio']} | {row['gym_resultado']} | {row['gazebo_resultado']} | {fmt(row['gym_tiempo_s'])} | {fmt(row['gazebo_tiempo_s'])} | {fmt(row['gym_longitud_m'])} | {fmt(row['gazebo_longitud_m'])} |")
    lines += ['', '## Interpretación', '',
              f'La diferencia Gymnasium menos Gazebo es de {discrepancy:.1f} puntos porcentuales de éxito. ',
              'El entorno rápido usa cinemática ideal y Gazebo añade aceleración limitada, contactos y posibles deslizamientos. Los resultados describen esta muestra de 20 escenarios; no atribuyen por sí solos una causa concreta a cada fallo.', '',
              f"La edad de los escaneos usados por el monitor fue de {fmt(diagnostics['edad_scan_media_s'])} s de media, {fmt(diagnostics['edad_scan_p95_s'])} s en el percentil 95 y {fmt(diagnostics['edad_scan_max_s'])} s como máximo. Esta edad incluye la adquisición y entrega del LiDAR; no equivale al tiempo de inferencia de la red. Su presencia es una diferencia medible respecto al paso instantáneo del entorno rápido, sin demostrar por sí sola causalidad de los fallos.", '',
              'Resultados pareados (Gymnasium → Gazebo):']
    for (left, right), count in sorted(compared.items()):
        lines.append(f'- {left} → {right}: {count} episodios.')
    lines += ['', '## Integridad y alcance', '',
              f"Se registraron {len(data['intentos_infraestructura'])} incidencias o intentos inválidos de infraestructura. Se conservan en `progreso.json` y `resumen.json` y no se cuentan como fallos de la política. Las colisiones y los tiempos agotados válidos se cuentan una sola vez y no se repiten para mejorar la tasa.",
              'El resultado es únicamente del DQN. La comparación de cinco casos con A* perfecto, A* desactualizado, difuso continuo y difuso discretizado sigue pendiente.', '',
              '## Evidencia', '',
              '- `politica_evaluada.npz`: pesos fijos de este lote.',
              '- `evaluacion_gym.json`: referencia del entorno rápido.',
              '- `episodios.csv` y `comparacion_gym_gazebo.csv`: métricas y comparación pareada.',
              '- `simulacion/evaluaciones/dqn/<ejecucion_id>/`: JSON, trayectoria y decisiones de cada ejecución.',
              '- `progreso.json`: punto de reanudación y registro de incidencias.',
              '- `comparacion.png`: figura del lote.', '']
    (root / 'informe.md').write_text('\n'.join(lines), encoding='utf-8')
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), constrained_layout=True)
    groups = ['Gymnasium', 'Gazebo']
    bottom = np.zeros(2)
    for outcome, label, color in [('meta', 'Meta', '#27805c'), ('colision', 'Colisión', '#c45d4c'),
                                   ('tiempo_agotado', 'Tiempo agotado', '#c49434')]:
        counts = np.array([sum(r['resultado'] == outcome for r in gym_rows),
                           sum(r['resultado'] == outcome for r in rows)])
        axes[0].bar(groups, counts, bottom=bottom, label=label, color=color)
        bottom += counts
    axes[0].set_ylim(0, len(rows)+1)
    axes[0].set_ylabel('Episodios')
    axes[0].legend()
    axes[0].set_title('Resultado de los mismos 20 escenarios')
    x = [p['episodio'] for p in pairs]
    axes[1].plot(x, [p['gym_tiempo_s'] for p in pairs], 'o-', color='#147d92', label='Gymnasium')
    axes[1].plot(x, [p['gazebo_tiempo_s'] for p in pairs], 's-', color='#535ca4', label='Gazebo')
    axes[1].set_xlabel('Episodio')
    axes[1].set_ylabel('Duración simulada (s)')
    axes[1].set_xticks(range(1, len(rows)+1, 2))
    axes[1].legend()
    axes[1].set_title('Incluye meta, colisión y límite de tiempo')
    for axis in axes:
        axis.grid(axis='y', alpha=.2)
    fig.suptitle('Evaluación DQN con política fija y epsilon cero')
    fig.savefig(root / 'comparacion.png', dpi=170)
    plt.close(fig)
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directorio', type=Path)
    args = parser.parse_args()
    result = create_report(args.directorio)
    print(json.dumps(result['gazebo'], indent=2))


if __name__ == '__main__':
    main()
