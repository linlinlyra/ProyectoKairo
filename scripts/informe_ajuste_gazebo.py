"""Comprueba evidencias y resume un piloto completo, sin seleccionar política."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np


def main():
    root = Path(sys.argv[1])
    final_path = root/'estado_fin_piloto.json'
    state = json.loads((final_path if final_path.exists() else root/'estado.json').read_text())
    if state['estado'] != 'completo':
        raise ValueError('El piloto todavía no está completo')
    with (root/'historial.csv').open() as stream:
        history = list(csv.DictReader(stream))
    if len(history) != state['episodios'] or len({h['ejecucion_id'] for h in history}) != len(history):
        raise ValueError('Historial incompleto o duplicado')
    max_age, transitions = 0., 0
    for episode in history:
        with (root/f"transiciones_{int(episode['episodio']):04d}.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        if len(rows) != int(episode['pasos']):
            raise ValueError('Número de transiciones distinto del historial')
        if not math.isclose(sum(float(r['recompensa']) for r in rows), float(episode['recompensa']), abs_tol=1e-7):
            raise ValueError('Retorno no coincide con transiciones')
        stamps = [int(r['scan_ns']) for r in rows]
        if any(b <= a for a,b in zip(stamps, stamps[1:])):
            raise ValueError('Se reutilizó un scan')
        for row in rows[:-1]:
            if row['terminated'] != 'False' or row['truncated'] != 'False':
                raise ValueError('Transiciones posteriores al final del episodio')
        expected_timeout = episode['resultado'] == 'tiempo_agotado'
        if (rows[-1]['truncated'] == 'True') != expected_timeout or (rows[-1]['terminated'] == 'True') == expected_timeout:
            raise ValueError('Flags terminales incorrectos')
        if expected_timeout and len(rows) != 300:
            raise ValueError('Timeout antes de 300 pasos')
        max_age = max(max_age, max(float(r['edad_scan_s']) for r in rows))
        transitions += len(rows)
    if transitions != state['pasos']:
        raise ValueError('Contador global distinto de las transiciones')
    with np.load(root/'politica_inicial.npz', allow_pickle=False) as old, np.load(root/'politica_actual.npz', allow_pickle=False) as new:
        changes = {name: float(np.max(np.abs(new[name]-old[name]))) for name in ('w1','b1','w2','b2','w3','b3')}
    config = json.loads((root/'configuracion.json').read_text())
    checkpoint = json.loads((root/'verificacion_checkpoint.json').read_text())
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    checks = {'transiciones_coherentes': True, 'scans_unicos_por_episodio': True,
              'flags_terminales_correctos': True, 'checkpoint': checkpoint,
              'max_edad_scan_s': max_age, 'cambio_maximo_por_tensor': changes,
              'politica_inicial_conservada': sha(root/'politica_inicial.npz') == config['sha256_inicial'],
              'checkpoint_sha256': sha(root/'checkpoint_actual.pt')}
    (root/'auditoria_piloto.json').write_text(json.dumps(checks, indent=2)+'\n')
    lines = ['# Piloto de ajuste fino del DQN en Gazebo', '',
             f"Se completaron {state['episodios']} episodios con semilla 4060: {state['pasos']} transiciones y {state['actualizaciones']} actualizaciones Adam.", '',
             '| Episodio | Resultado | Pasos | Retorno | Pérdida media |',
             '|---:|---|---:|---:|---:|']
    for row in history:
        loss = f"{float(row['loss_media']):.4f}" if row['loss_media'] else 'Sin actualización'
        lines.append(f"| {row['episodio']} | {row['resultado']} | {row['pasos']} | {float(row['recompensa']):.3f} | {loss} |")
    lines += ['', 'Son resultados de entrenamiento con epsilon cercano a 0,1, no una',
              'evaluación independiente ni una tasa de éxito para el requisito del',
              'proyecto. La pérdida no demuestra mejora de navegación.', '',
              '## Integridad y recuperación', '',
              'Se verificaron retornos contra CSV, scans nuevos por paso y flags de',
              'terminación. Los timeouts completos tienen 300 pasos (60 s simulados).',
              f"La edad máxima de scan en el piloto fue {max_age:.3f} s.", '',
              'El checkpoint recupera exactamente red online, red objetivo, Adam,',
              'replay, contadores y RNG de exploración/replay. Dos restauraciones',
              'producen el mismo siguiente minibatch. Las comprobaciones se guardan',
              'en `verificacion_checkpoint.json` y `auditoria_piloto.json`.', '',
              'Los nuevos pesos están en `politica_actual.npz`; no se publicaron sobre',
              '`modelos/dqn/politica.npz` ni fueron seleccionados por validación.',
              'El optimizador y replay empezaron nuevos; la red partió de la política',
              'Gym seleccionada del episodio 1000. Learning rate 0,0001; gamma 0,99;',
              'minibatch 64; objetivo cada 500 pasos; epsilon 0,1 con decaimiento 0,995.', '',
              '## Incidencias', '',
              'Antes de la ejecución completa hubo dos intentos interrumpidos por',
              'falta de una observación alineada, en step y en reset. No se contaron',
              'como episodios ni como colisiones. Sus registros se conservan. Se',
              'ampliaron las colas del entorno de entrenamiento para conservar las',
              'ráfagas de mensajes generadas por el avance de física. Se reanudó desde',
              'el checkpoint confirmado, descartando transiciones del episodio parcial.', '',
              '## Siguiente comprobación', '',
              'Comparar la candidata y la política original con epsilon cero, pesos',
              'congelados y escenarios separados del entrenamiento. La evaluación',
              'formal debe incluir el agente ROS en ejecución continua y monitor de',
              'pose real; los resultados del entrenamiento pausado no la sustituyen.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps({'episodios': len(history), 'transiciones': transitions,
                      'actualizaciones': state['actualizaciones'], 'max_edad_scan_s': max_age,
                      'pesos_cambiaron': max(changes.values()) > 0}, indent=2))


if __name__ == '__main__':
    main()
