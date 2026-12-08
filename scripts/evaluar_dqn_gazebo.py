"""Lote persistente de episodios Gazebo con la política DQN fija."""
import argparse
import csv
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
from pathlib import Path
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool

from kairo_control.escenarios import crear_escenario
from kairo_control.gestor_episodios import GestorEpisodios, guardar_json
from metricas_evaluacion import comparar, resumir


def write_csv(path, rows):
    if not rows:
        return
    tmp = path.with_name(path.name+'.tmp')
    with tmp.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def evaluate_batch(root, weights, seed=2027, episodes=20, max_attempts=2, timeout=300):
    root = Path(root)
    scene_root = root / 'simulacion'
    digest = hashlib.sha256(Path(weights).read_bytes()).hexdigest()
    gym_path = root / 'evaluacion_gym.json'
    gym = json.loads(gym_path.read_text(encoding='utf-8'))
    if gym['semilla'] != seed or len(gym['episodios']) != episodes:
        raise ValueError('La evaluación Gym no coincide en semilla y número de episodios')
    progress_path = root / 'progreso.json'
    if progress_path.exists():
        progress = json.loads(progress_path.read_text(encoding='utf-8'))
        if (progress['semilla'] != seed or progress['episodios_solicitados'] != episodes or
                progress['sha256_politica'] != digest):
            raise ValueError('No se puede mezclar este lote con otra semilla, política o tamaño')
        records, attempts = progress['episodios'], progress['intentos_infraestructura']
        resumir(records, episodes)
    else:
        records, attempts = [], []
    node = GestorEpisodios()
    started = time.monotonic()
    completed = {r['episodio'] for r in records}

    def save(state, current=None, detail=None):
        progress = {'estado': state, 'semilla': seed, 'episodios_solicitados': episodes,
                    'sha256_politica': digest, 'episodio_actual': current, 'detalle': detail,
                    'episodios_completados': len(records), 'episodios': records,
                    'intentos_infraestructura': attempts,
                    'segundos_sesion': time.monotonic()-started,
                    'actualizado_utc': datetime.now(timezone.utc).isoformat()}
        guardar_json(progress_path, progress)
        summary = resumir(records, episodes)
        guardar_json(root / 'resumen.json', {'semilla': seed, 'sha256_politica': digest,
                     'gazebo': summary, 'gym_tasa_exito': gym['tasa_exito'],
                     'brecha_exito_puntos_porcentuales': 100*(gym['tasa_exito']-summary['tasa_exito']) if records else None,
                     'episodios': records, 'intentos_infraestructura': attempts})
        write_csv(root / 'episodios.csv', records)
        write_csv(root / 'comparacion_gym_gazebo.csv', comparar(records, gym))

    try:
        save('evaluando')
        for episode in range(1, episodes+1):
            if episode in completed:
                continue
            for attempt in range(1, max_attempts+1):
                save('preparando', episode)
                uid = None
                try:
                    applied = node.aplicar(crear_escenario(seed, episode), scene_root)
                    uid = applied['ejecucion_id']
                    result_path = scene_root / 'evaluaciones/dqn' / uid / 'resultado.json'
                    heartbeat = [time.monotonic()]

                    def finished():
                        if time.monotonic()-heartbeat[0] >= 5:
                            save('evaluando', episode,
                                 f't_sim={node.sim_ns*1e-9:.1f}' if node.sim_ns is not None else 'esperando reloj')
                            heartbeat[0] = time.monotonic()
                        return result_path.exists()

                    node.esperar(finished, timeout=timeout, detalle=f'fin del episodio {episode}')
                    result = json.loads(result_path.read_text(encoding='utf-8'))
                    if result.get('episodio_valido') is not True:
                        raise RuntimeError(f'Evaluación inválida: {result.get("resultado")}')
                    if result.get('decisiones_con_tiempo', 0) < 1:
                        raise RuntimeError('El agente no registró decisiones durante el episodio')
                    record = {key: result[key] for key in (
                        'episodio', 'semilla', 'ejecucion_id', 'resultado', 'episodio_valido',
                        'pasos', 'tiempo_simulado_s', 'longitud_trayectoria_m', 'distancia_meta_m',
                        'min_centro_m', 'decisiones_con_tiempo', 'tiempo_decision_medio_ms',
                        'tiempo_decision_max_ms', 'pasos_sin_registro')}
                    record['resultado_path'] = str(result_path)
                    records.append(record)
                    records.sort(key=lambda r: r['episodio'])
                    completed.add(episode)
                    save('evaluando', episode)
                    print(json.dumps({'episodio': episode, 'resultado': record['resultado'],
                                      'pasos': record['pasos'], 'tiempo_s': record['tiempo_simulado_s'],
                                      'completados': len(records),
                                      'exitos': sum(r['resultado'] == 'meta' for r in records)}), flush=True)
                    node.esperar(node.quieto, timeout=30, detalle='robot detenido tras el episodio')
                    break
                except (RuntimeError, OSError, ValueError, KeyError) as exc:
                    attempts.append({'episodio': episode, 'intento': attempt,
                                     'ejecucion_id': uid, 'error': str(exc)})
                    save('revisando_infraestructura', episode, str(exc))
                    if episode in completed or attempt == max_attempts:
                        raise
            # Un fallo de política (colisión o timeout válido) se cuenta una vez:
            # solo se repiten fallos de infraestructura o evaluaciones inválidas.
        save('completo')
        return json.loads((root / 'resumen.json').read_text(encoding='utf-8'))
    except BaseException as exc:
        save('interrumpido', detail=str(exc))
        raise
    finally:
        for _ in range(5):
            node.cmd.publish(Twist())
            node.enable.publish(Bool(data=False))
            node.drenar(.05)
        node.destroy_node()


def main():
    parser = argparse.ArgumentParser(description='Evaluar DQN en un lote de Gazebo')
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--pesos', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=2027)
    parser.add_argument('--episodios', type=int, default=20)
    parser.add_argument('--espera', type=float, default=300)
    args = parser.parse_args()
    if args.episodios < 1 or args.seed < 0 or not math.isfinite(args.espera) or args.espera <= 0:
        parser.error('Parámetros de lote inválidos')
    args.salida.mkdir(parents=True, exist_ok=True)
    with (args.salida / '.lote.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rclpy.init(args=[], signal_handler_options=SignalHandlerOptions.NO)
        try:
            summary = evaluate_batch(args.salida, args.pesos, args.seed, args.episodios, timeout=args.espera)
            print(json.dumps(summary['gazebo'], indent=2), flush=True)
        finally:
            rclpy.shutdown()


if __name__ == '__main__':
    main()
