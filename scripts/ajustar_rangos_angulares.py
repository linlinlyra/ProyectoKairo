"""Ensamble empírico: ajusta cada maniobra conservando sus parámetros juntos."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from modelo_angular_limitado import predict


def sample_member(members, rng):
    if not members:
        raise ValueError('El conjunto no puede estar vacío')
    return dict(members[int(rng.integers(len(members)))]['parametros'])


def main():
    project = Path(__file__).resolve().parents[1]
    output = Path(sys.argv[1])
    references = [project/'resultados/dqn/frenado_20261108_093730_pZYYO1',
                  project/'resultados/dqn/frenado_20261108_094320_B28HL8']
    aa, bb, dd = np.meshgrid(np.linspace(.3, 1.8, 16), np.linspace(.3, 1.8, 16), np.linspace(0., .2, 5), indexing='ij')
    a, b, d = aa.ravel(), bb.ravel(), dd.ravel()
    members, hashes = [], []
    for root in references:
        hashes.append(hashlib.sha256((root/'modelo_evaluado.sdf').read_bytes()).hexdigest())
        for case in json.loads((root/'protocolo.json').read_text())['ensayos']:
            folder = root/case['nombre']
            if (folder/'registro_incompleto.json').exists():
                raise ValueError('Traza incompleta')
            with (folder/'muestras.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            manifest = json.loads((folder/'escenario_actual.json').read_text())
            commands = json.loads((folder/'ordenes.json').read_text())
            t = np.array([float(r['tiempo_s']) for r in rows])
            y = np.unwrap(np.array([float(r['real_yaw']) for r in rows])-manifest['robot_medido']['yaw_rad'])
            predictions = predict(t, commands, a, b, d)
            loss = np.mean((predictions-y[:, None])**2, axis=0)
            index = int(np.argmin(loss))
            params = {'acceleration': float(a[index]), 'braking': float(b[index]), 'delay': float(d[index])}
            fitted = predict(t, commands, **params, dt_max=.005)
            members.append({'ensayo': case['nombre'], 'uuid': manifest['ejecucion_id'], 'parametros': params,
                'rmse_ajuste_rad': float(np.sqrt(np.mean((fitted-y)**2))),
                'limite_busqueda_alcanzado': bool(params['acceleration'] in (.3,1.8) or params['braking'] in (.3,1.8) or params['delay'] == .2)})
    if len(members) != 9 or len({m['uuid'] for m in members}) != 9 or len(set(hashes)) != 1:
        raise ValueError('Fuentes duplicadas, incompletas o con modelos distintos')
    ranges = {key: {'min': min(m['parametros'][key] for m in members), 'max': max(m['parametros'][key] for m in members)}
              for key in ('acceleration', 'braking', 'delay')}
    result = {'modelo_fisico_sha256': hashes[0], 'miembros': members, 'rangos_descriptivos': ranges,
        'muestreo_candidato': 'Elegir uniformemente uno de los nueve tripletes al comenzar un episodio y mantenerlo; no combinar parámetros independientes.',
        'probabilidades_calibradas': False,
        'criterio_previo_validacion': {'cobertura_min': .9, 'max_fuera_banda_rad': .15, 'rmse_mejor_miembro_fijo_max_rad': .15},
        'limite': 'Conjunto empírico de condiciones diferentes, no distribución física identificada ni intervalo de confianza.'}
    (output/'rangos_congelados.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
