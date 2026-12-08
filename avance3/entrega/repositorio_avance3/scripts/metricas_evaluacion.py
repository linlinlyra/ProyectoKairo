"""Agregación de lotes, sin dependencias ROS."""
import math
from statistics import mean

VALID_ENDINGS = {'meta', 'colision', 'tiempo_agotado'}


def resumir(rows, requested=20):
    if not rows:
        return {'episodios_validos': 0, 'episodios_solicitados': requested, 'muestra_completa': False,
                'exitos': 0, 'colisiones': 0, 'tiempos_agotados': 0, 'tasa_exito': None,
                'tiempo_medio_s': None, 'longitud_media_m': None,
                'tiempo_medio_exitos_s': None, 'longitud_media_exitos_m': None,
                'decisiones_con_tiempo': 0, 'tiempo_decision_medio_ms': None,
                'tiempo_decision_max_ms': None, 'cumple_umbral_70_pct': None}
    episodes = [r['episodio'] for r in rows]
    if len(set(episodes)) != len(episodes):
        raise ValueError('Hay episodios duplicados en el lote')
    for row in rows:
        if row['resultado'] not in VALID_ENDINGS or row.get('episodio_valido') is not True:
            raise ValueError('Una evaluación inválida no puede contarse como resultado de la política')
        for key in ('tiempo_simulado_s', 'longitud_trayectoria_m'):
            if not math.isfinite(row[key]) or row[key] < 0:
                raise ValueError(f'Métrica inválida: {key}')
    successes = [r for r in rows if r['resultado'] == 'meta']
    timed = [r for r in rows if r.get('decisiones_con_tiempo', 0) > 0 and
             r.get('tiempo_decision_medio_ms') is not None]
    decisions = sum(r['decisiones_con_tiempo'] for r in timed)
    rate = len(successes)/len(rows)
    complete = len(rows) == requested
    return {
        'episodios_validos': len(rows), 'episodios_solicitados': requested, 'muestra_completa': complete,
        'exitos': len(successes), 'colisiones': sum(r['resultado'] == 'colision' for r in rows),
        'tiempos_agotados': sum(r['resultado'] == 'tiempo_agotado' for r in rows),
        'tasa_exito': rate, 'tiempo_medio_s': mean(r['tiempo_simulado_s'] for r in rows),
        'longitud_media_m': mean(r['longitud_trayectoria_m'] for r in rows),
        'tiempo_medio_exitos_s': mean(r['tiempo_simulado_s'] for r in successes) if successes else None,
        'longitud_media_exitos_m': mean(r['longitud_trayectoria_m'] for r in successes) if successes else None,
        'decisiones_con_tiempo': decisions,
        'tiempo_decision_medio_ms': sum(r['tiempo_decision_medio_ms']*r['decisiones_con_tiempo'] for r in timed)/decisions if decisions else None,
        'tiempo_decision_max_ms': max(r['tiempo_decision_max_ms'] for r in timed) if timed else None,
        'cumple_umbral_70_pct': rate >= .7 if complete else None,
    }


def comparar(gazebo_rows, gym_result):
    if not gazebo_rows:
        return []
    gym = {r['episodio']: r for r in gym_result['episodios']}
    if len(gym) != len(gym_result['episodios']):
        raise ValueError('Hay episodios Gymnasium duplicados')
    pairs = []
    for row in gazebo_rows:
        if row['episodio'] not in gym:
            raise ValueError('Falta el episodio correspondiente de Gymnasium')
        other = gym[row['episodio']]
        pairs.append({'episodio': row['episodio'], 'gazebo_resultado': row['resultado'],
                      'gym_resultado': other['resultado'], 'gazebo_tiempo_s': row['tiempo_simulado_s'],
                      'gym_tiempo_s': other['tiempo_simulado_s'],
                      'gazebo_longitud_m': row['longitud_trayectoria_m'],
                      'gym_longitud_m': other['longitud_m']})
    return pairs
