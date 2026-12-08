"""Audita reposo, sensores y primeras observaciones de reinicios controlados."""
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np
from kairo_control.politica_dqn import NumpyPolicy


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def movement(samples, target=None):
    samples = sorted({s['ns']: s for s in samples}.values(), key=lambda s: s['ns'])
    if target is not None:
        # No convertir la recolocación instantánea del robot en velocidad física.
        # Conservar solo el segmento final ya situado en la pose solicitada.
        segment = []
        for sample in reversed(samples):
            if (math.hypot(sample['x']-target['x'], sample['y']-target['y']) > .015 or
                    abs(wrap(sample['yaw']-target['yaw_rad'])) > .03):
                break
            segment.append(sample)
        samples = list(reversed(segment))
    if len(samples) < 4:
        raise ValueError('Menos de cuatro poses en la ventana de reposo')
    first, last = samples[0], samples[-1]
    duration = (last['ns']-first['ns'])*1e-9
    if duration < .24:
        raise ValueError('Ventana de reposo menor de 0,24 segundos')
    return {'duracion_s': duration,
        'v_media_neta_m_s': math.hypot(last['x']-first['x'], last['y']-first['y'])/duration,
        'w_media_neta_rad_s': abs(wrap(last['yaw']-first['yaw']))/duration,
        'w_media_neta_con_signo_rad_s': wrap(last['yaw']-first['yaw'])/duration,
        'excursion_pos_max_m': max(math.hypot(s['x']-last['x'], s['y']-last['y']) for s in samples),
        'excursion_yaw_max_rad': max(abs(wrap(s['yaw']-last['yaw'])) for s in samples),
        'ultimo_ns': last['ns']}


def main():
    root = Path(sys.argv[1])
    summary = json.loads((root/'resumen.json').read_text())
    cases = summary['ensayos']
    if len(cases) != 6 or len({s['ejecucion_id'] for s in cases}) != 6:
        raise ValueError('Se requieren seis ensayos con UUID distintos')
    policy = NumpyPolicy(root/'politica_evaluada.npz')
    output, rows, first_states = [], [], []
    for case in cases:
        folder = root/f"ensayo_{case['ensayo']}"
        scene = json.loads((folder/'escenario.json').read_text())
        traces = [json.loads(line) for line in (folder/'traza.jsonl').read_text().splitlines()]
        floor = scene['inicio_sim_ns']
        end_previous = next(s for s in traces if s['tipo'] == 'fin_preacondicionamiento')['ns']
        previous = movement([s for s in traces if s['tipo'] == 'mundo'
                             and end_previous-350_000_000 <= s['ns'] <= end_previous])
        at_reset = movement([s for s in traces if s['tipo'] == 'mundo'
                             and floor-350_000_000 <= s['ns'] <= floor], scene['robot'])
        odom = sorted([s for s in traces if s['tipo'] == 'odom' and s['ns'] <= floor], key=lambda s: s['ns'])[-1]
        states = sorted([s for s in traces if s['tipo'] == 'estado'
                         and s.get('ejecucion_id') == case['ejecucion_id']], key=lambda s: s['scan_ns'])
        if len(states) < 3 or any(s['fuente_pose'] != 'mundo_idealizado' for s in states):
            raise ValueError('Estados insuficientes o fuente incorrecta')
        if len({s['scan_ns'] for s in states}) != len(states):
            raise ValueError('Estado publicado dos veces para el mismo scan')
        initial = states[0]
        first_states.append(initial['estado'])
        robot = scene['robot']
        measured = scene['robot_medido']
        pos_error = math.hypot(robot['x']-measured['x'], robot['y']-measured['y'])
        yaw_error = abs(wrap(robot['yaw_rad']-measured['yaw_rad']))
        delay = (initial['scan_ns']-floor)*1e-9
        state_age = (initial['publicacion_ns']-initial['scan_ns'])*1e-9
        odom_age = (floor-odom['ns'])*1e-9
        world_age = (floor-at_reset['ultimo_ns'])*1e-9
        after = [s for s in traces if s['tipo'] == 'mundo' and floor <= s['ns'] <= floor+800_000_000]
        max_motion = max(math.hypot(s['x']-measured['x'], s['y']-measured['y']) for s in after)
        previous_w = previous['w_media_neta_con_signo_rad_s']
        condition_confirmed = (abs(previous_w) < .02 if case['condicion_previa'] == 'reposo'
            else previous_w > .1 if case['condicion_previa'] == 'giro_izquierda' else previous_w < -.1)
        checks = {'preacondicionamiento_confirmado': condition_confirmed,
            'posicion_colocada': pos_error <= .015, 'orientacion_colocada': yaw_error <= .03,
            'reposo_mundo': at_reset['v_media_neta_m_s'] < .005 and at_reset['w_media_neta_rad_s'] < .02,
            'reposo_odom': abs(odom['v']) < .005 and abs(odom['w']) < .02,
            'datos_reposo_recientes': 0 <= odom_age <= .1 and 0 <= world_age <= .1,
            'estados_posteriores_al_reinicio': all(s['scan_ns'] >= floor for s in states),
            'primer_scan_en_un_periodo_mas_margen': 0 <= delay <= .25,
            'primer_estado_reciente': 0 <= state_age <= .3,
            'sin_desplazamiento_residual_mayor_5mm': max_motion <= .005}
        item = {'ensayo': case['ensayo'], 'condicion_previa': case['condicion_previa'],
            'ejecucion_id': case['ejecucion_id'], 'movimiento_previo': previous,
            'reposo_antes_liberar': at_reset, 'odom_al_liberar': odom,
            'edad_odom_s': odom_age, 'edad_mundo_s': world_age,
            'error_colocacion_m': pos_error, 'error_colocacion_yaw_rad': yaw_error,
            'primer_scan_tras_inicio_s': delay, 'edad_primer_estado_s': state_age,
            'desplazamiento_posterior_max_m': max_motion,
            'primera_observacion': initial['estado'],
            'primera_accion_calculada_no_ejecutada': int(policy.act(initial['estado'])),
            'comprobaciones': checks, 'cumple': all(checks.values())}
        output.append(item)
        rows.append({k: item[k] for k in ('ensayo', 'condicion_previa', 'cumple',
            'error_colocacion_m', 'primer_scan_tras_inicio_s', 'edad_primer_estado_s',
            'desplazamiento_posterior_max_m', 'primera_accion_calculada_no_ejecutada')})
    observed = np.array(first_states)
    spans = np.ptp(observed, axis=0).tolist()
    result = {'ensayos': output, 'cumplen': sum(s['cumple'] for s in output),
        'amplitud_primera_observacion_normalizada': spans,
        'acciones_iniciales_calculadas': [s['primera_accion_calculada_no_ejecutada'] for s in output],
        'alcance': 'Seis reinicios en una sesión; no prueba de navegación ni determinismo exacto.'}
    (root/'auditoria.json').write_text(json.dumps(result, indent=2)+'\n')
    with (root/'reinicios.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# Verificación del reinicio de episodios', '',
        'Seis reinicios del escenario 4070/3: dos desde reposo, dos después de giro izquierdo y dos de giro derecho.',
        'Se conserva el gestor original y la física. Cada movimiento previo dura 1,5 s en un centro libre.',
        'Tras el reinicio se ordena cero movimiento; no se ejecuta el controlador DQN ni se evalúa navegación.',
        'La primera acción se calcula fuera de línea con los pesos originales, a partir del estado registrado.', '',
        '| Ensayo | Condición previa | Posición inicial: error (mm) | Primer scan tras inicio (ms) | Acción calculada | Cumple |',
        '|---:|---|---:|---:|---:|---|']
    for item in output:
        lines.append(f"| {item['ensayo']} | {item['condicion_previa']} | {item['error_colocacion_m']*1000:.3f} | {item['primer_scan_tras_inicio_s']*1000:.1f} | {item['primera_accion_calculada_no_ejecutada']} | {'Sí' if item['cumple'] else 'No'} |")
    lines += ['', f"Cumplen todas las comprobaciones: {result['cumplen']}/6.", '',
        'Se comprueban velocidad neta mundial <0,005 m/s y giro neto <0,02 rad/s en una ventana de al menos 0,24 s;',
        'velocidades de odometría bajo esos umbrales; antigüedad de ambas poses ≤0,1 s;',
        'posición colocada dentro de 15 mm, orientación dentro de 0,03 rad y desplazamiento residual ≤5 mm',
        'durante 0,8 s sin órdenes de avance. Se exige que no entren escaneos anteriores al reinicio,',
        'primer scan dentro de 0,25 s y edad del primer estado ≤0,3 s. Son criterios diagnósticos declarados, no cambios del gestor.', '',
        'La ventana de reposo se restringe al segmento continuo posterior a la recolocación, dentro de la tolerancia de pose.',
        'Se excluye el salto de teletransporte y se conserva la duración mínima de 0,24 s; no se trata el salto como movimiento físico.',
        'Las velocidades netas no descartan oscilaciones internas ni exponen el estado interno del plugin de motores.',
        'Las excursiones de pose y las velocidades previas reales se conservan en auditoria.json.',
        'La fase del sensor de 5 Hz no se reinicia al colocar el robot: el tiempo hasta el siguiente escaneo puede variar.',
        'Una primera acción igual no implica estados idénticos, ni trayectorias deterministas.',
        'No se atribuye la colisión histórica a una causa concreta por estos seis ensayos.',
        'No se cambian pesos ni modelo, no se cuenta éxito de navegación y no se usa la semilla reservada 4090.', '']
    (root/'informe.md').write_text('\n'.join(lines))
    print(json.dumps({'cumplen': result['cumplen'], 'acciones_iniciales_calculadas': result['acciones_iniciales_calculadas'],
        'amplitud_primera_observacion_normalizada': spans}, indent=2))


if __name__ == '__main__':
    main()
