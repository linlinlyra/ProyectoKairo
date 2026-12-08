"""Protocolo y auditoría de tres escenarios pareados; no es prueba formal."""
import hashlib
import json
from pathlib import Path
import statistics
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(root, project):
    root.mkdir(parents=True, exist_ok=True)
    files = [project/'modelos/kairo_burger_wsl/model.sdf',
             project/'mundos/arena_2x2_wsl.sdf', project/'modelos/dqn/politica.npz']
    files += list((project/'ros2_ws/src/kairo_control/kairo_control').glob('*.py'))
    files += [project/'ros2_ws/src/kairo_control/launch/kairo.launch.py',
              project/'scripts/registrar_deriva.py', project/'scripts/evaluar_dqn_gazebo.py']
    protocol = {'semilla': 4070, 'episodios_por_fuente': 3,
        'orden': ['ruedas', 'mundo_idealizado'], 'epsilon': 0,
        'sigma_pos_m': 0.005, 'sigma_yaw_rad': 0.01, 'sigma_dist_m': 0.01,
        'alcance': 'Diagnóstico sobre escenarios de validación ya observados; no prueba formal.',
        'sha256': {str(f.relative_to(project)): sha(f) for f in files}}
    path = root/'protocolo.json'
    if path.exists():
        if json.loads(path.read_text()) != protocol:
            raise ValueError('Cambió el protocolo; crear otro directorio')
    else:
        path.write_text(json.dumps(protocol, indent=2)+'\n')
        for role in protocol['orden']:
            (root/role).mkdir()
            (root/role/'politica_evaluada.npz').write_bytes(files[2].read_bytes())
    for role in protocol['orden']:
        if sha(root/role/'politica_evaluada.npz') != sha(files[2]):
            raise ValueError('La política congelada no coincide')


def report(root, project):
    prepare(root, project)  # Verifica también que código, física y pesos no cambiaron.
    protocol = json.loads((root/'protocolo.json').read_text())
    scenes, records, diagnostics, uuids, incidents = {}, {}, {}, set(), {}
    for role in protocol['orden']:
        progress = json.loads((root/role/'progreso.json').read_text())
        if progress['estado'] != 'completo' or progress['semilla'] != 4070:
            raise ValueError('Lote incompleto o semilla incorrecta')
        if progress['sha256_politica'] != sha(root/role/'politica_evaluada.npz'):
            raise ValueError('Pesos incorrectos')
        rows = progress['episodios']
        if sorted(r['episodio'] for r in rows) != [1, 2, 3]:
            raise ValueError('Muestra incompleta')
        records[role] = rows
        incidents[role] = progress['intentos_infraestructura']
        scenes[role] = {}
        ids = set()
        for row in rows:
            uid = row['ejecucion_id']
            if uid in uuids:
                raise ValueError('UUID duplicado')
            uuids.add(uid)
            ids.add(uid)
            evidence = json.loads(Path(row['resultado_path']).read_text())
            if not evidence.get('fuente_pose_evaluacion', '').startswith('Gazebo PosePublisher'):
                raise ValueError('Monitor sin pose real')
            scenes[role][row['episodio']] = {k: evidence['configuracion'][k]
                                           for k in ('robot', 'meta', 'obstaculos')}
        samples = [json.loads(line) for line in (root/role/'deriva.jsonl').read_text().splitlines()]
        samples = [s for s in samples if s['ejecucion_id'] in ids]
        if {s['ejecucion_id'] for s in samples} != ids or any(s['fuente_pose'] != role for s in samples):
            raise ValueError('Diagnóstico ausente o fuente incorrecta')
        diagnostics[role] = {'muestras': len(samples),
            'error_ruedas_pos_max_m': max(s['error_pos_m'] for s in samples),
            'error_ruedas_pos_mediana_m': statistics.median(s['error_pos_m'] for s in samples),
            'error_ruedas_yaw_max_rad': max(s['error_yaw_rad'] for s in samples),
            'edad_estado_media_s': statistics.mean(s['edad_estado_s'] for s in samples),
            'desfase_pose_max_s': max(s['desfase_pose_s'] for s in samples)}
    if scenes['ruedas'] != scenes['mundo_idealizado']:
        raise ValueError('Escenarios nominales diferentes')
    result = {'resultados': records, 'diagnostico': diagnostics, 'uuid_unicos': len(uuids),
              'geometria_nominal_igual': True, 'incidencias': incidents,
              'politica_y_fisica_sin_cambios': True, 'prueba_formal': False}
    (root/'comparacion.json').write_text(json.dumps(result, indent=2)+'\n')
    lines = ['# Diagnóstico de localización en Gazebo', '',
        'Política original congelada; tres escenarios de validación (4070) por fuente.',
        'Ejecución ROS continua, sin aprendizaje. Se conserva la odometría de ruedas en /odom.',
        'En mundo_idealizado solo la localización del estado usa pose del mundo, con el mismo ruido añadido una vez.', '',
        '| Episodio | Ruedas | Mundo idealizado |', '|---:|---|---|']
    for a, b in zip(records['ruedas'], records['mundo_idealizado']):
        lines.append(f"| {a['episodio']} | {a['resultado']} | {b['resultado']} |")
    lines += ['', '| Fuente para el estado | Metas | Deriva ruedas máxima (m) | Edad media estado (s) |',
              '|---|---:|---:|---:|']
    for role in protocol['orden']:
        d = diagnostics[role]
        wins = sum(r['resultado'] == 'meta' for r in records[role])
        lines.append(f"| {role} | {wins}/3 | {d['error_ruedas_pos_max_m']:.3f} | {d['edad_estado_media_s']:.4f} |")
    lines += ['', 'La deriva se mide entre ruedas alineadas al inicio y pose real, emparejadas a menos de 60 ms.',
        'Sus máximos proceden de trayectorias diferentes; no son una comparación de precisión de dos sensores.',
        'El monitor de metas y trayectorias usa pose real en ambos lotes; la colisión usa LiDAR completo.',
        'Se verificaron seis UUID distintos, escenarios nominales iguales, fuentes activas y hashes de código, física y pesos.',
        'Los lotes son sucesivos y tienen una ejecución por escenario; física y entrega de mensajes pueden variar.',
        'Una diferencia de resultado es evidencia diagnóstica, no una estimación causal concluyente ni una mejora del robot real.',
        'Esta muestra reutiliza validación y no demuestra el 70 % en veinte pruebas independientes.',
        'No se cambió la configuración predeterminada, no se publicaron otros pesos y no se usó la semilla reservada 4090.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps({k: v for k, v in result.items() if k != 'resultados'}, indent=2))


if __name__ == '__main__':
    action, root, project = sys.argv[1:4]
    {'preparar': prepare, 'informe': report}[action](Path(root), Path(project))
