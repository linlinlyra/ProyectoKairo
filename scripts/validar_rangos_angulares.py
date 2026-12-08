"""Contrasta un conjunto congelado de respuestas con secuencias nuevas."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from modelo_angular_limitado import predict


def main():
    root = Path(sys.argv[1])
    frozen = json.loads((root/'rangos_congelados.json').read_text())
    if hashlib.sha256((root/'modelo_evaluado.sdf').read_bytes()).hexdigest() != frozen['modelo_fisico_sha256']:
        raise ValueError('Modelo físico diferente')
    cases = json.loads((root/'protocolo.json').read_text())['ensayos']
    summary = json.loads((root/'resumen.json').read_text())
    if len(summary) != 2 or {r['nombre'] for r in summary} != {c['nombre'] for c in cases}:
        raise ValueError('Secuencias incompletas')
    members = frozen['miembros']
    parameters = {key: [m['parametros'][key] for m in members] for key in ('acceleration','braking','delay')}
    calibration_ids = {m['uuid'] for m in members}
    figure, axes = plt.subplots(2, 1, figsize=(12, 9), constrained_layout=True)
    results = []
    for case, ax in zip(cases, axes):
        folder = root/case['nombre']
        if (folder/'registro_incompleto.json').exists():
            raise ValueError('Registro marcado como incompleto')
        manifest = json.loads((folder/'escenario_actual.json').read_text())
        if manifest['ejecucion_id'] in calibration_ids:
            raise ValueError('Se reutilizaron datos de ajuste')
        commands = json.loads((folder/'ordenes.json').read_text())
        with (folder/'muestras.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        t = np.array([float(r['tiempo_s']) for r in rows])
        duration = sum(s['duracion_s'] for s in case['segmentos'])
        if len(t) < 30 or t[-1] < duration-.15 or np.any(np.diff(t) <= 0) or len(commands) != len(case['segmentos']):
            raise ValueError('Cobertura o secuencia insuficiente')
        y = np.unwrap(np.array([float(r['real_yaw']) for r in rows])-manifest['robot_medido']['yaw_rad'])
        predictions = predict(t, commands, **parameters, dt_max=.005)
        lower, upper = np.min(predictions, axis=1), np.max(predictions, axis=1)
        outside = np.maximum(np.maximum(lower-y, y-upper), 0.)
        coverage = float(np.mean(outside <= 1e-6))  # Solo tolerancia numérica, ~0.000057 grados.
        errors = np.sqrt(np.mean((predictions-y[:, None])**2, axis=0))
        oracle = float(np.min(errors))
        criteria = frozen['criterio_previo_validacion']
        passed = coverage >= criteria['cobertura_min'] and max(outside) <= criteria['max_fuera_banda_rad'] and oracle <= criteria['rmse_mejor_miembro_fijo_max_rad']
        results.append({'ensayo': case['nombre'], 'uuid': manifest['ejecucion_id'],
            'muestras': len(t), 'cobertura_empirica': coverage, 'max_fuera_banda_rad': float(max(outside)),
            'rmse_mejor_miembro_fijo_oraculo_rad': oracle, 'rmse_medio_miembros_rad': float(np.mean(errors)),
            'anchura_media_banda_rad': float(np.mean(upper-lower)), 'anchura_maxima_banda_rad': float(max(upper-lower)),
            'cumple': bool(passed)})
        for prediction in predictions.T:
            ax.plot(t, prediction, color='tab:blue', alpha=.18, linewidth=.7)
        ax.fill_between(t, lower, upper, color='tab:blue', alpha=.15, label='Min–max de 9 modelos; no intervalo de confianza')
        ax.plot(t, y, color='black', linewidth=2, label='Pose real')
        for command in commands:
            ax.axvline(command['tiempo_s'], color='gray', alpha=.2)
        ax.set(title=case['nombre'], xlabel='Tiempo simulado (s)', ylabel='Cambio de yaw (rad)')
        ax.grid(alpha=.2)
        ax.legend(fontsize=8)
    figure.savefig(root/'envolvente_angular.png', dpi=140)
    plt.close(figure)
    result = {'rangos_congelados': frozen['rangos_descriptivos'], 'criterio': frozen['criterio_previo_validacion'],
        'tolerancia_numerica_cobertura_rad': 1e-6,
        'parametros_reajustados': False, 'cubre_estas_secuencias_segun_criterio': all(r['cumple'] for r in results),
        'ensayos': results, 'limite': 'Envolvente descriptiva; no probabilidad calibrada ni éxito de navegación.',
        'nota_oraculo': 'El mejor miembro se elige usando la trayectoria real solo para diagnóstico; no mide precisión de un modelo elegido antes del episodio.'}
    (root/'validacion.json').write_text(json.dumps(result, indent=2)+'\n')
    lines = ['# Conjunto empírico de respuestas angulares', '',
        'Se ajustó un triplete por cada una de nueve maniobras previas. Se congeló',
        'el conjunto antes de ejecutar estas dos secuencias nuevas. Cada triplete',
        'se mantiene fijo durante toda una trayectoria; no se cambia por paso.', '',
        'Rangos descriptivos:', '', '```json', json.dumps(frozen['rangos_descriptivos'], indent=2), '```', '',
        '| Secuencia | Cobertura min–max | Máximo fuera (rad) | RMSE mejor miembro fijo, oráculo (rad) | Anchura media (rad) | Cumple |',
        '|---|---:|---:|---:|---:|---|']
    for r in results:
        lines.append(f"| {r['ensayo']} | {100*r['cobertura_empirica']:.1f} % | {r['max_fuera_banda_rad']:.3f} | {r['rmse_mejor_miembro_fijo_oraculo_rad']:.3f} | {r['anchura_media_banda_rad']:.3f} | {'Sí' if r['cumple'] else 'No'} |")
    lines += ['', 'Criterio previo, en ambas secuencias: cobertura ≥90 %, máximo fuera',
        'de banda ≤0,15 rad y al menos un miembro fijo con RMSE ≤0,15 rad.', '',
        '**Resultado:** '+('cumple el criterio descriptivo en estas dos secuencias.' if result['cubre_estas_secuencias_segun_criterio'] else 'no cumple el criterio en ambas secuencias.'), '',
        'La envolvente no es un intervalo de confianza ni una probabilidad de',
        'cobertura futura. Se usa una tolerancia numérica de 0,000001 rad.',
        'Su anchura también se informa: cubrir usando una banda',
        'amplia no equivale a predecir con precisión. El mejor miembro es un',
        'oráculo elegido tras ver la pose real; no se usa en el controlador.', '',
        'Para un entrenamiento experimental se podría elegir uniformemente un',
        'triplete al iniciar el episodio y mantenerlo, conservando su correlación.',
        'Ese muestreo no representa frecuencias físicas estimadas. No se han',
        'integrado estos modelos en Gym ni se han cambiado pesos o parámetros físicos.', '',
        'Una ejecución por secuencia; nueve ajustes sobre condiciones distintas.',
        'Algunos ajustes pueden tocar los límites de la rejilla; se indican en',
        '`rangos_congelados.json`. Estos mínimos y máximos no son límites físicos',
        'demostrados. Faltan dinámica lineal y odometría completa.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
