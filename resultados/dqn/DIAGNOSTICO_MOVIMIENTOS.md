# Diagnóstico de movimientos rectos y giros

Se realizaron ocho ensayos abiertos en Gazebo, con DQN y monitor de
episodios desactivados. Cada ensayo parte del centro, con reset verificado
y referencia odométrica alineada. Los seis cilindros se colocaron fuera
de la zona central de ensayo. No se modificaron pesos ni parámetros
físicos durante estos ensayos.

## Resultado

Las rectas en X y en Y concuerdan bien con la odometría: el error final
de posición fue 0,2 mm y 4,9 mm, respectivamente. Eso no apoya un error
constante de rotación o traslación en la transformación inicial.

Los giros muestran un retraso físico y una diferencia de orientación que
la odometría de ruedas no representa. Los arcos suaves llegan a una
pendiente angular casi igual a la orden, pero conservan un desfase inicial.
En los giros cerrados usados por el DQN, el error de orientación final
alcanzó aproximadamente 61° a izquierda y 48° a derecha en tres segundos.

| Ensayo | Orden v / w | Rapidez real (m/s) | Velocidad angular real (rad/s) | Error posición final (m) | Error yaw final (rad) |
|---|---|---:|---:|---:|---:|
| Recta X | 0,15 / 0 | 0,1500 | 0,0000 | 0,0002 | ≈0 |
| Recta Y | 0,15 / 0 | 0,1480 | ≈0 | 0,0049 | ≈0 |
| Giro en sitio izquierda | 0 / +1,2 | 0,0220 | +0,8983 | 0,0618 | −0,8947 |
| Giro en sitio derecha | 0 / −1,2 | 0,0152 | −0,9494 | 0,0528 | +0,8353 |
| Arco suave izquierda | 0,15 / +0,5 | 0,1429 | +0,4997 | 0,0651 | −0,1784 |
| Arco suave derecha | 0,15 / −0,5 | 0,1518 | −0,5000 | 0,0475 | +0,0974 |
| Giro cerrado izquierda | 0,05 / +1,2 | 0,0342 | +0,9605 | 0,0169 | −1,0601 |
| Giro cerrado derecha | 0,05 / −1,2 | 0,0633 | −1,0773 | 0,1144 | +0,8370 |

Las rectas, arcos suaves y giros cerrados duran 3 s; los giros en sitio,
2 s. Rapidez y pendiente angular se estiman desde 0,5 s. Ese intervalo
todavía incluye parte del transitorio: las pendientes no deben usarse
como factores constantes de calibración. Por ejemplo, al final de los
giros en sitio la velocidad angular ya se acerca más a la orden.

## Interpretación y límites

El error crece durante el movimiento de giro, no solo al aplicar el reset.
El robot real de la simulación también se desplaza en los giros en sitio,
aunque la odometría declare velocidad lineal prácticamente nula. Esto
demuestra una discrepancia dinámica entre odometría de ruedas y pose
real, sin identificar todavía un único parámetro físico responsable.

No conviene ajustar una traslación fija ni multiplicar todas las órdenes
angulares por un mismo factor: la respuesta cambia con velocidad lineal,
sentido y tiempo desde el arranque. Tampoco se debe sustituir la entrada
del controlador por la pose real para ocultar la deriva.

Estos ensayos son diagnósticos individuales, sin repeticiones estadísticas.
No prueban la tasa de éxito del DQN ni permiten explicar todas las
colisiones. La pose real se usa como referencia de medición. Cada pareja
mundo–odom admite un máximo de 30 ms de separación temporal.

## Evidencia

- `movimientos_20261108_005615/`: seis ensayos, resumen JSON, CSV de
  muestras, manifiestos de reset, informe y `giros.png`.
- `movimientos_20261108_010025/`: los dos giros cerrados usados por DQN,
  con la misma estructura.
- `movimientos_ejecucion.log` y `movimientos_cerrados.log`: ejecución.

## Próximo paso

Probar una modificación física por vez, empezando por los contactos de
las ruedas y del apoyo trasero, y repetir estos ensayos para comparar
respuesta angular y deriva. Si queda una diferencia física consistente,
incorporar al entorno de entrenamiento la respuesta transitoria medida
y validar con escenarios separados. Mantener las cinco acciones y los
criterios de evaluación del proyecto.

## Reproducción en WSL

```bash
bash /mnt/c/ProyectoKairo/scripts/medir_movimientos_wsl.sh
bash /mnt/c/ProyectoKairo/scripts/medir_movimientos_wsl.sh --cerrados
```

Cada ejecución crea un directorio nuevo. Para generar su figura e informe:

```bash
~/kairo_gym_venv/bin/python /mnt/c/ProyectoKairo/scripts/graficar_movimientos.py RUTA_DEL_DIRECTORIO
```
