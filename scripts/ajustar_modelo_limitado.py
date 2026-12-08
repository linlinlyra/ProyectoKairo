"""Ajusta solo con las nueve maniobras de frenado/inversión ya registradas."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from modelo_angular_limitado import predict


def main():
    project = Path(__file__).resolve().parents[1]
    output = Path(sys.argv[1])
    sources = [project/'resultados/dqn/frenado_20261108_093730_pZYYO1',
               project/'resultados/dqn/frenado_20261108_094320_B28HL8']
    aa, bb, dd = np.meshgrid(np.linspace(.3, 1.8, 16), np.linspace(.3, 1.8, 16), np.linspace(0., .2, 5), indexing='ij')
    a, b, d = aa.ravel(), bb.ravel(), dd.ravel()
    loss = np.zeros_like(a)
    traces, hashes = [], []
    for root in sources:
        hashes.append(hashlib.sha256((root/'modelo_evaluado.sdf').read_bytes()).hexdigest())
        protocol = json.loads((root/'protocolo.json').read_text())
        for case in protocol['ensayos']:
            folder = root/case['nombre']
            if (folder/'registro_incompleto.json').exists():
                raise ValueError('No ajustar con registros incompletos')
            with (folder/'muestras.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            manifest = json.loads((folder/'escenario_actual.json').read_text())
            commands = json.loads((folder/'ordenes.json').read_text())
            t = np.array([float(r['tiempo_s']) for r in rows])
            y = np.unwrap(np.array([float(r['real_yaw']) for r in rows])-manifest['robot_medido']['yaw_rad'])
            predictions = predict(t, commands, a, b, d)
            loss += np.mean((predictions-y[:, None])**2, axis=0)
            traces.append({'nombre': case['nombre'], 'uuid': manifest['ejecucion_id'],
                           'directorio': str(folder), 't': t, 'y': y, 'commands': commands})
    if len(traces) != 9 or len({r['uuid'] for r in traces}) != 9 or len(set(hashes)) != 1:
        raise ValueError('Calibración incompleta, duplicada o con modelos distintos')
    best = int(np.argmin(loss))
    parameters = {'acceleration': float(a[best]), 'braking': float(b[best]), 'delay': float(d[best])}
    records = []
    for trace in traces:
        y = predict(trace['t'], trace['commands'], **parameters, dt_max=.005)
        records.append({'ensayo': trace['nombre'], 'uuid': trace['uuid'], 'directorio': trace['directorio'],
                        'rmse_ajuste_rad': float(np.sqrt(np.mean((y-trace['y'])**2)))})
    result = {'modelo': 'Velocidad angular continua con límites separados al acelerar y frenar; ganancia fija 1.',
              'modelo_fisico_sha256': hashes[0], 'parametros': parameters,
              'unidades': 'acceleration y braking en rad/s²; delay en s',
              'seleccion': 'MSE de yaw con igual peso para cada una de las nueve maniobras; rejilla 0.3..1.8 rad/s² y retardo 0..0.2 s.',
              'criterio_validacion': {'rmse_max_rad': .15, 'error_max_rad': .30, 'debe_mejorar_ideal': True},
              'ensayos_calibracion': records, 'estado': 'candidato; pendiente de validación en secuencias nuevas'}
    (output/'modelo_congelado.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
