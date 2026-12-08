"""Auditoría y comparación pareada de original/candidata en tiempo continuo."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from metricas_evaluacion import resumir


def pair_results(original, candidate):
    if len({r['episodio'] for r in original}) != len(original) or len({r['episodio'] for r in candidate}) != len(candidate):
        raise ValueError('Episodios duplicados')
    a, b = {r['episodio']: r for r in original}, {r['episodio']: r for r in candidate}
    if a.keys() != b.keys():
        raise ValueError('No son los mismos episodios')
    pairs = [{'episodio': i, 'original': a[i]['resultado'], 'candidata': b[i]['resultado'],
              'tiempo_original_s': a[i]['tiempo_simulado_s'], 'tiempo_candidata_s': b[i]['tiempo_simulado_s']}
             for i in sorted(a)]
    counts = {'ambas_meta': 0, 'solo_original_meta': 0, 'solo_candidata_meta': 0, 'ninguna_meta': 0}
    for pair in pairs:
        x, y = pair['original'] == 'meta', pair['candidata'] == 'meta'
        key = 'ambas_meta' if x and y else 'solo_original_meta' if x else 'solo_candidata_meta' if y else 'ninguna_meta'
        counts[key] += 1
    return pairs, counts


def main():
    root = Path(sys.argv[1])
    protocol = json.loads((root/'protocolo.json').read_text())
    n, seed = protocol['episodios_por_politica'], protocol['semilla']
    summaries, all_rows, scenes, attempts = {}, {}, {}, {}
    for role in ('original','candidata'):
        folder = root/role
        progress = json.loads((folder/'progreso.json').read_text())
        data = json.loads((folder/'resumen.json').read_text())
        digest = hashlib.sha256((folder/'politica_evaluada.npz').read_bytes()).hexdigest()
        if digest != protocol['politicas'][role] or data['sha256_politica'] != digest or data['semilla'] != seed or progress['estado'] != 'completo':
            raise ValueError('Lote incompleto o pesos/semilla distintos')
        rows = data['episodios']
        if {r['episodio'] for r in rows} != set(range(1,n+1)):
            raise ValueError('Faltan episodios de la muestra prevista')
        summaries[role] = resumir(rows, n)
        all_rows[role] = rows
        attempts[role] = data['intentos_infraestructura']
        scenes[role] = {}
        for row in rows:
            evidence = json.loads(Path(row['resultado_path']).read_text())
            if not evidence.get('fuente_pose_evaluacion','').startswith('Gazebo PosePublisher'):
                raise ValueError('No se evaluó con pose real')
            scenario = evidence['configuracion']
            scenes[role][row['episodio']] = {key: scenario[key] for key in ('robot','meta','obstaculos')}
    if scenes['original'] != scenes['candidata']:
        raise ValueError('Los escenarios geométricos no coinciden')
    pairs, counts = pair_results(all_rows['original'], all_rows['candidata'])
    difference = 100*(summaries['candidata']['tasa_exito']-summaries['original']['tasa_exito'])
    result = {'semilla': seed, 'episodios_por_politica': n, 'epsilon': 0.,
              'resumen': summaries, 'diferencia_exito_candidata_puntos': difference,
              'pareados': counts, 'episodios': pairs, 'incidencias_infraestructura': attempts,
              'escenarios_iguales': True, 'fuente_pose_real_verificada': True,
              'politica_publicada_reemplazada': False}
    (root/'comparacion.json').write_text(json.dumps(result, indent=2)+'\n')
    with (root/'comparacion.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(pairs[0]))
        writer.writeheader()
        writer.writerows(pairs)
    fig, ax = plt.subplots(figsize=(8, 5), constrained_layout=True)
    bottom = [0, 0]
    for key, label, color in [('exitos','Meta','#2b9d68'),('colisiones','Colisión','#df7358'),('tiempos_agotados','Tiempo agotado','#d5ac45')]:
        values = [summaries[r][key] for r in ('original','candidata')]
        ax.bar(['Original','Candidata'], values, bottom=bottom, label=label, color=color)
        bottom = [a+b for a,b in zip(bottom, values)]
    ax.axhline(.7*n, linestyle='--', color='black', label='70 %: 14 metas')
    ax.set(ylim=(0,n+1), ylabel='Episodios', title=f'Gazebo continuo · semilla {seed} · epsilon 0')
    ax.legend(loc='upper center', bbox_to_anchor=(.5,-.12), ncol=2)
    fig.savefig(root/'comparacion.png', dpi=150)
    plt.close(fig)
    lines = ['# Comparación de política original y candidata', '',
        f'{n} episodios nuevos por política, semilla {seed}, epsilon cero y pesos congelados.',
        'Agente ROS en ejecución continua; meta y trayectoria medidas con pose real.', '',
        '| Política | Metas | Colisiones | Tiempos agotados | Éxito | Cumple 70 % |',
        '|---|---:|---:|---:|---:|---|']
    for role in ('original','candidata'):
        s = summaries[role]
        lines.append(f"| {role} | {s['exitos']} | {s['colisiones']} | {s['tiempos_agotados']} | {100*s['tasa_exito']:.1f} % | {'Sí' if s['cumple_umbral_70_pct'] else 'No'} |")
    lines += ['', f'Diferencia candidata − original: {difference:+.1f} puntos porcentuales.', '',
        f"Metas de ambas: {counts['ambas_meta']}; solo original: {counts['solo_original_meta']}; solo candidata: {counts['solo_candidata_meta']}; ninguna: {counts['ninguna_meta']}.", '',
        'Se verificaron pesos, muestra completa, geometría nominal idéntica y',
        'uso de pose real en cada resultado. Colisión por LiDAR completo <0,13 m;',
        'meta <0,15 m; máximo 300 pasos de 0,2 s. Las trayectorias y muestras de',
        'cada ejecución se conservan en los subdirectorios de cada política.', '',
        'La candidata recibió solo cinco episodios de ajuste fino con semilla',
        '4060. Estos escenarios 4080 no se usaron para entrenarla ni reajustarla.',
        'Cada resultado válido se contó una vez. Los errores de infraestructura',
        'se conservan aparte y no se cuentan como fallos de la política.', '',
        f"Incidencias registradas: original {len(attempts['original'])}, candidata {len(attempts['candidata'])}.", '',
        'Una ejecución por escenario y política, en dos lotes sucesivos: primero',
        'original y después candidata. La geometría es la misma; la física y el',
        'ruido pueden variar. Esta muestra no demuestra por sí sola superioridad',
        'general ni elimina la incertidumbre estadística.', '',
        'La política publicada no se reemplazó automáticamente. Los resultados',
        'históricos calculados con el monitor odométrico anterior no son la',
        'referencia de esta comparación. Las evaluaciones Gym auxiliares sirven',
        'al registro del lote; la tabla compara únicamente Gazebo continuo.', '',
        '## Correspondencia por escenario', '', '| Episodio | Original | Candidata |', '|---:|---|---|']
    lines += [f"| {p['episodio']} | {p['original']} | {p['candidata']} |" for p in pairs]
    (root/'informe.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
