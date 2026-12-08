"""Audita selección y resume entrenamiento separado de validación."""
import csv
import json
from pathlib import Path
import sys
import numpy as np
from kairo_gym.dqn import DQNAgent
from kairo_gym.policy import NumpyPolicy
from kairo_gym.train_gazebo import sha256
from kairo_gym.train_gazebo_validated import best_validation


def main():
    root = Path(sys.argv[1])
    state = json.loads((root/'estado.json').read_text())
    if state['estado'] != 'completo':
        raise ValueError('El entrenamiento no está completo')
    config = json.loads((root/'configuracion.json').read_text())
    selection = json.loads((root/'seleccion.json').read_text())
    with (root/'historial.csv').open() as stream:
        history = list(csv.DictReader(stream))
    with (root/'validaciones.csv').open() as stream:
        validations_csv = list(csv.DictReader(stream))
    validations = state['validaciones']
    if len(history) != state['episodios'] or len(validations_csv) != len(validations):
        raise ValueError('Historial incompleto')
    if sum(int(r['pasos']) for r in history) != state['pasos']:
        raise ValueError('No coincide el número de pasos')
    best = best_validation(validations)
    if best['episodio_entrenamiento'] != selection['episodio_seleccionado']:
        raise ValueError('La selección no corresponde al mejor resultado con desempate antiguo')
    train_ids = {r['ejecucion_id'] for r in history}
    val_ids = []
    if len(train_ids) != len(history):
        raise ValueError('Episodios de entrenamiento duplicados')
    for record in validations:
        folder = root/f"validacion_{record['episodio_entrenamiento']:04d}"
        if sha256(folder/'politica_evaluada.npz') != record['sha256_politica']:
            raise ValueError('Pesos de validación cambiados')
        results = [json.loads((folder/f'resultado_{i:02d}.json').read_text()) for i in range(1,4)]
        if any(r['semilla'] != 4070 or r['sha256_politica'] != record['sha256_politica'] for r in results):
            raise ValueError('Validación mezclada')
        if sum(r['resultado']=='meta' for r in results) != record['metas'] or not record['sin_cambios_replay_pesos_rng']:
            raise ValueError('Contador de metas o aislamiento incorrecto')
        val_ids += [r['ejecucion_id'] for r in results]
    if len(set(val_ids)) != len(val_ids) or train_ids.intersection(val_ids):
        raise ValueError('UUID repetido entre entrenamiento/validación')
    if sha256(root/'politica_mejor.npz') != best['sha256_politica']:
        raise ValueError('La política mejor no coincide con la evaluada')
    chosen, data = DQNAgent.restore(root/'checkpoint_mejor.pt')
    selected_policy = NumpyPolicy(root/'politica_mejor.npz')
    original = NumpyPolicy(root/'politica_inicial.npz')
    for i, layer in enumerate((chosen.online.layers[0],chosen.online.layers[2],chosen.online.layers[4]),1):
        np.testing.assert_array_equal(layer.weight.detach().numpy(),selected_policy.arrays[f'w{i}'])
        np.testing.assert_array_equal(layer.bias.detach().numpy(),selected_policy.arrays[f'b{i}'])
    if data['completed'] != best['episodio_entrenamiento']:
        raise ValueError('El checkpoint mejor pertenece a otro episodio')
    changes = {key:float(np.max(np.abs(selected_policy.arrays[key]-original.arrays[key]))) for key in original.arrays}
    audit = {'entrenamiento_uuid_unicos':len(train_ids),'validacion_uuid_unicos':len(val_ids),
        'uuid_compartidos':0,'seleccion_y_pesos_coherentes':True,
        'episodio_seleccionado':best['episodio_entrenamiento'],'metas_mejor':best['metas'],
        'cambio_maximo_por_tensor_mejor_vs_original':changes,
        'pesos_mejores_iguales_a_original':max(changes.values())==0.,
        'inicial_conservada':sha256(root/'politica_inicial.npz')==config['sha256_inicial'],
        'semilla_prueba_no_utilizada':config['semilla_prueba_reservada']}
    (root/'auditoria_seleccion.json').write_text(json.dumps(audit,indent=2)+'\n')
    lines = ['# Ajuste fino con validación periódica', '',
        f"Se completaron {state['episodios']} episodios acumulados de entrenamiento (semilla 4100), {state['pasos']} transiciones y {state['actualizaciones']} actualizaciones.",
        'Se partió de la política original, con replay/Adam nuevos, learning rate',
        '0,00005 y epsilon inicial 0,2 con decaimiento 0,995 y mínimo 0,05.', '',
        '## Selección por validación', '',
        '| Checkpoint de entrenamiento | Metas / 3 | Colisiones | Tiempos agotados | Retorno medio |',
        '|---:|---:|---:|---:|---:|']
    for record in validations:
        lines.append(f"| {record['episodio_entrenamiento']} | {record['metas']}/3 | {record['colisiones']} | {record['tiempos_agotados']} | {record['recompensa_media']:.3f} |")
    lines += ['', f"**Checkpoint seleccionado: {best['episodio_entrenamiento']}, con {best['metas']}/3 metas en validación.**", '',
        'La selección solo cambia si aumenta el número de metas; los empates',
        'conservan el checkpoint anterior. El checkpoint 0 representa la política',
        'original antes de aprender. La recompensa media no rompe empates.', '',
        'Los tres escenarios de semilla 4070 son validación reutilizada para',
        'seleccionar, no una prueba independiente. Epsilon cero y sin añadir',
        'transiciones al replay, actualizar pesos ni consumir RNG de exploración.',
        'Se conservaron resultados válidos al reanudar. La prueba formal de veinte',
        'episodios queda pendiente en escenarios nuevos (4090 reservado); no se',
        'reutiliza 4080 para seleccionar pesos y llamarlo prueba nueva.', '',
        '## Entrenamiento', '', '| Episodio | Resultado | Pasos | Retorno |', '|---:|---|---:|---:|']
    lines += [f"| {r['episodio']} | {r['resultado']} | {r['pasos']} | {float(r['recompensa']):.3f} |" for r in history]
    lines += ['', '## Archivos e integridad', '',
        '`checkpoint_actual.pt` y `politica_actual.npz` conservan el último estado',
        'de aprendizaje. `checkpoint_mejor.pt` y `politica_mejor.npz` corresponden',
        'a la selección validada, aunque gane la inicial. `seleccion.json` guarda',
        'la regla y el episodio. Las validaciones congeladas y sus CSV están en',
        '`validacion_NNNN/`; la auditoría verificó UUID, hashes, metas y coherencia',
        'entre política y checkpoint seleccionado. La restauración del último',
        'checkpoint se verificó con redes, Adam, replay, contadores y RNG.', '',
        'No se reemplazó la política publicada. El resultado sobre tres escenarios',
        'no demuestra el 70 % requerido en veinte episodios de Gazebo continuo.', '']
    provenance = root/'continuacion.json'
    if provenance.exists():
        continuation = json.loads(provenance.read_text(encoding='utf-8-sig'))
        inherited = continuation['episodios_heredados']
        lines += ['## Procedencia de la continuación', '',
            f"Se heredaron {inherited} episodios confirmados y se ejecutaron {len(history)-inherited} adicionales en este directorio.",
            f"Origen: `{continuation['origen']}`.",
            'Se restauraron redes, optimizador, replay y RNG desde el último checkpoint,',
            'sin reiniciar el aprendizaje. Las validaciones heredadas se conservaron;',
            'las nuevas corresponden a los hitos posteriores. El experimento de origen permanece intacto.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps(audit,indent=2))


if __name__ == '__main__':
    main()
