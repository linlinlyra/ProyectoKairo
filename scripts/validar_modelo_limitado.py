"""Evalúa el modelo congelado en secuencias nuevas; no ajusta parámetros."""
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
from validar_transiciones import ideal, predict as first_order


def main():
    root = Path(sys.argv[1])
    frozen = json.loads((root/'modelo_congelado.json').read_text())
    previous = json.loads((root/'modelo_anterior.json').read_text())
    model_hash = hashlib.sha256((root/'modelo_evaluado.sdf').read_bytes()).hexdigest()
    if frozen['modelo_fisico_sha256'] != model_hash or previous['modelo_sha256'] != model_hash:
        raise ValueError('El modelo físico no coincide con la calibración')
    cases = json.loads((root/'protocolo.json').read_text())['ensayos']
    summary = json.loads((root/'resumen.json').read_text())
    if len(summary) != 2 or {r['nombre'] for r in summary} != {c['nombre'] for c in cases}:
        raise ValueError('Validación incompleta')
    calibration_ids = {r['uuid'] for r in frozen['ensayos_calibracion']}
    figure, axes = plt.subplots(2, 1, figsize=(12, 9), constrained_layout=True)
    results = []
    for case, ax in zip(cases, axes):
        folder = root/case['nombre']
        if (folder/'registro_incompleto.json').exists():
            raise ValueError('Registro incompleto')
        manifest = json.loads((folder/'escenario_actual.json').read_text())
        if manifest['ejecucion_id'] in calibration_ids:
            raise ValueError('Se reutilizaron datos de calibración')
        commands = json.loads((folder/'ordenes.json').read_text())
        with (folder/'muestras.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        t = np.array([float(r['tiempo_s']) for r in rows])
        if len(t) < 30 or t[-1] < 3.85 or np.any(np.diff(t) <= 0) or len(commands) != 6:
            raise ValueError('Datos de validación insuficientes')
        y = np.unwrap(np.array([float(r['real_yaw']) for r in rows])-manifest['robot_medido']['yaw_rad'])
        limited = predict(t, commands, **frozen['parametros'], dt_max=.005)
        old = first_order(t, commands, previous['ajuste_conjunto_por_sentido'])
        baseline = ideal(t, commands)
        rmse = lambda p: float(np.sqrt(np.mean((p-y)**2)))
        maximum = float(np.max(np.abs(limited-y)))
        criteria = frozen['criterio_validacion']
        accepted = rmse(limited) <= criteria['rmse_max_rad'] and maximum <= criteria['error_max_rad'] and rmse(limited) < rmse(baseline)
        results.append({'ensayo': case['nombre'], 'uuid': manifest['ejecucion_id'], 'muestras': len(t),
            'rmse_limitado_rad': rmse(limited), 'rmse_anterior_rad': rmse(old),
            'rmse_ideal_rad': rmse(baseline), 'max_error_limitado_rad': maximum, 'cumple': accepted})
        ax.plot(t, y, label='Pose real')
        ax.plot(t, limited, '--', label='Aceleración/frenado limitados')
        ax.plot(t, old, ':', label='Primer orden anterior')
        ax.plot(t, baseline, alpha=.5, label='Cinemática ideal')
        for command in commands:
            ax.axvline(command['tiempo_s'], color='gray', alpha=.2)
        ax.set(title=case['nombre'], xlabel='Tiempo simulado (s)', ylabel='Cambio de yaw (rad)')
        ax.grid(alpha=.2)
        ax.legend(fontsize=8)
    figure.savefig(root/'validacion_limitado.png', dpi=140)
    plt.close(figure)
    result = {'parametros_congelados': frozen['parametros'], 'parametros_reajustados': False,
              'criterio': frozen['criterio_validacion'], 'validado_en_estas_secuencias': all(r['cumple'] for r in results),
              'ensayos': results, 'alcance': 'Dos secuencias nuevas; no valida dinámica lineal, odometría ni éxito del DQN.'}
    (root/'validacion.json').write_text(json.dumps(result, indent=2)+'\n')
    lines = ['# Modelo angular con aceleración y frenado limitados', '',
             'Se ajustó con nueve maniobras previas y se congeló antes de ejecutar',
             'dos secuencias nuevas con las cinco acciones originales. No se usaron',
             'estas secuencias para seleccionar ni reajustar parámetros.', '',
             'Parámetros congelados:', '', '```json', json.dumps(frozen['parametros'], indent=2), '```', '',
             '| Secuencia | RMSE ideal | RMSE primer orden | RMSE limitado | Máximo limitado | Cumple |',
             '|---|---:|---:|---:|---:|---|']
    for r in results:
        lines.append(f"| {r['ensayo']} | {r['rmse_ideal_rad']:.3f} | {r['rmse_anterior_rad']:.3f} | {r['rmse_limitado_rad']:.3f} | {r['max_error_limitado_rad']:.3f} | {'Sí' if r['cumple'] else 'No'} |")
    lines += ['', 'Errores en radianes. Criterio previo: ambas secuencias con RMSE ≤0,15,',
              'máximo ≤0,30 y mejora sobre la cinemática ideal.', '',
              '**Resultado:** '+('cumple en estas dos secuencias.' if result['validado_en_estas_secuencias'] else 'no cumple el criterio en ambas secuencias; no declarar dinámica validada.'), '',
              'El modelo conserva velocidad angular al cambiar de acción, frena hasta',
              'cero antes de acelerar en el nuevo sentido y aplica un retardo común.',
              'Ganancia fija 1; límites compartidos entre sentidos. Paso numérico 5 ms.', '',
              'Una ejecución por secuencia. No identifica parámetros físicos únicos',
              'ni explica toda la variabilidad. No modifica el modelo físico, Gym,',
              'los pesos ni la evaluación formal de navegación. Falta la respuesta',
              'lineal y la evolución de odometría respecto a la pose real.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
