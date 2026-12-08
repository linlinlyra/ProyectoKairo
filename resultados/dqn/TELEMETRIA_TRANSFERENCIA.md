# Instrumentación y primera prueba

> Corrección posterior: «llegó a la meta» en esta prueba significa que el
> monitor odométrico lo declaró. La pose real registrada quedó lejos de
> la meta. Por tanto, esa llegada y el 50 % del lote anterior no constituyen
> resultados físicos validados. Se ha corregido el monitor para usar pose
> real en la evaluación y se debe repetir la muestra formal.

Se añadieron dos temas de diagnóstico sin cambiar las entradas de la red,
sus pesos ni las acciones: `/kairo/estado_diagnostico` conserva los sellos
del scan y la odometría y la pose usada para formar el estado;
`/kairo/decision_diagnostico` conserva el vector exacto usado, la acción,
la recepción del estado y el instante de publicación del comando.

El registrador independiente guarda además LiDAR completo, odometría y
poses reales publicadas por Gazebo en JSONL. La pose real se usa solo
para análisis, no como entrada de la política.

## Prueba diagnóstica, semilla 3031, episodio 1

- Llegó a la meta en 10,802 segundos simulados.
- Se emparejaron las 52 decisiones con el estado exacto correspondiente.
- Edad del scan de origen al decidir: media 0,5885 s, p95 0,60045 s,
  máximo 0,8 s. Es edad de adquisición a decisión, no tiempo de inferencia.
- Distancia mínima LiDAR contrastada con raycasting a pose real:
  44 pares, error absoluto medio 0,001768 m y máximo 0,028708 m.
- Diferencia entre posición odométrica alineada y pose real al instante
  de odometría: 49 pares, media 0,2612 m y máximo 0,9081 m. Este resultado
  requiere investigar la referencia de odometría y su evolución; todavía
  no permite atribuir el error a deslizamiento o calibración.

El emparejamiento de poses admite como máximo 30 ms de diferencia temporal.
No se interpola. Los pares fuera de tolerancia se excluyen y sus recuentos
se conservan en el análisis. Los registros originales permiten revisar
esas decisiones. La edad se obtiene de sellos en tiempo simulado.

Este episodio es una prueba diagnóstica, no una nueva estimación de éxito.
La referencia formal continúa siendo 50 % en el lote Gazebo anterior.
La política conserva el SHA-256
`4b1b3e2db07906db96eb569c55494ff6543b539dcdeb7514a5ca3ceb7269cbfd`.

## Archivos y reproducción

Directorio: `telemetria_20261108_001354/` junto a este documento.
Incluye `telemetria.jsonl`, `decisiones_emparejadas.json`, `analisis.json`,
`resultado.json` y los registros de ejecución.

```bash
bash /mnt/c/ProyectoKairo/scripts/diagnostico_transferencia_wsl.sh
```

Cada ejecución crea un directorio nuevo, compila el paquete ROS, ejecuta
un episodio con la semilla diagnóstica 3031, detiene sus propios procesos
y genera el análisis. Requiere el entorno Gym ya instalado.

El bridge terminó con código -11 durante el cierre posterior al resultado.
El episodio terminó y se verificó la parada antes de ese cierre; el registro
se cerró y el análisis pudo leerlo. No se interpreta ese fallo de cierre
como una colisión de la política.

## Siguiente trabajo

Medir cómo crece el error de odometría desde el reset y comprobar su marco;
después sincronizar la cadena scan → estado → decisión para reducir la
antigüedad observada. Mantener el LiDAR y las cinco acciones originales.
Validar las correcciones en escenarios diagnósticos antes de reentrenar.
