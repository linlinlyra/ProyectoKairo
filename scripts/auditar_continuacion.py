"""Comprueba procedencia e integridad de una continuación ya terminada."""
import csv
import json
from pathlib import Path
import sys

from kairo_gym.train_gazebo import sha256


def read_csv(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    root, source, project = map(Path, sys.argv[1:4])
    provenance = json.loads((root/'continuacion.json').read_text(encoding='utf-8-sig'))
    inherited = provenance['episodios_heredados']
    state = json.loads((root/'estado.json').read_text())
    history, previous = read_csv(root/'historial.csv'), read_csv(source/'historial.csv')
    checks = {'estado_completo': state['estado'] == 'completo',
        'objetivo_cumplido': len(history) == provenance['objetivo_acumulado'] == state['episodios'],
        'historial_heredado_identico': history[:inherited] == previous,
        'checkpoint_origen_sin_cambios': sha256(source/'checkpoint_actual.pt') == provenance['checkpoint_origen_sha256'],
        'politica_publicada_sin_cambios': sha256(project/'modelos/dqn/politica.npz') == provenance['politica_publicada_sha256'],
        'configuracion_identica': json.loads((root/'configuracion.json').read_text()) == json.loads((source/'configuracion.json').read_text()),
        'modelo_identico': sha256(root/'modelo_evaluado.sdf') == sha256(project/'modelos/kairo_burger_wsl/model.sdf'),
        'mundo_identico': sha256(root/'mundo_evaluado.sdf') == sha256(project/'mundos/arena_2x2_wsl.sdf')}
    inherited_validations = json.loads((source/'estado.json').read_text())['validaciones']
    for validation in inherited_validations:
        name = f"validacion_{validation['episodio_entrenamiento']:04d}"
        for filename in ('politica_evaluada.npz', 'checkpoint.pt', 'resumen.json',
                         'resultado_01.json', 'resultado_02.json', 'resultado_03.json'):
            checks[f'{name}/{filename}_heredado_identico'] = sha256(root/name/filename) == sha256(source/name/filename)
    added = history[inherited:]
    checks['episodios_adicionales_esperados'] = [int(r['episodio']) for r in added] == list(range(inherited+1, provenance['objetivo_acumulado']+1))
    steps = sum(int(r['pasos']) for r in added)
    checks['pasos_acumulados_coherentes'] = state['pasos'] == provenance['transiciones_heredadas']+steps
    audit = {'comprobaciones': checks, 'todas_correctas': all(checks.values()),
        'episodios_adicionales': len(added), 'transiciones_adicionales': steps,
        'actualizaciones_adicionales': state['actualizaciones']-provenance['actualizaciones_heredadas'],
        'episodios_acumulados': len(history), 'episodio_seleccionado': state['checkpoint_seleccionado']}
    (root/'auditoria_continuacion.json').write_text(json.dumps(audit, indent=2)+'\n')
    if not audit['todas_correctas']:
        raise AssertionError({k: v for k, v in checks.items() if not v})
    print(json.dumps(audit, indent=2))


if __name__ == '__main__':
    main()
