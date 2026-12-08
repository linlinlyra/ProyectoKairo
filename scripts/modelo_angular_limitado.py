"""Respuesta angular con límites separados de aceleración y frenado."""
import numpy as np


def predict(times, commands, acceleration, braking, delay=0., dt_max=.01):
    times = np.asarray(times, dtype=float)
    if np.any(times < 0) or np.any(np.diff(times) < 0) or dt_max <= 0:
        raise ValueError('Tiempos ordenados, no negativos y paso positivo')
    acceleration, braking, delay = np.broadcast_arrays(
        np.asarray(acceleration, dtype=float), np.asarray(braking, dtype=float), np.asarray(delay, dtype=float))
    if np.any(acceleration <= 0) or np.any(braking <= 0) or np.any(delay < 0):
        raise ValueError('Límites positivos y retardo no negativo')
    omega = np.zeros_like(acceleration)
    yaw = np.zeros_like(acceleration)
    output, now = [], 0.
    for time in times:
        while now < time-1e-12:
            dt = min(dt_max, time-now)
            target = np.zeros_like(acceleration)
            for command in commands:
                target = np.where(now+dt/2 >= command['tiempo_s']+delay, command['w'], target)
            delta = target-omega
            limit = np.where(omega*delta < 0, braking, acceleration)
            next_omega = omega+np.clip(delta, -limit*dt, limit*dt)
            # Al invertir: frenar hasta cero y acelerar en el tiempo restante.
            crosses = (omega*target < 0) & (np.abs(omega) < braking*dt)
            zero_time = np.abs(omega)/braking
            rest = np.maximum(0., dt-zero_time)
            after_zero = np.sign(target)*np.minimum(np.abs(target), acceleration*rest)
            integral = .5*(omega+next_omega)*dt
            integral = np.where(crosses, .5*omega*zero_time+.5*after_zero*rest, integral)
            next_omega = np.where(crosses, after_zero, next_omega)
            yaw = yaw+integral
            omega = next_omega
            now += dt
        output.append(yaw.copy())
    return np.array(output)
