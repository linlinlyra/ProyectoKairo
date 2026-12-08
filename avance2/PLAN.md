# Alcance de cierre del Avance 2

Fuente de requisitos: sección 5 y tabla de entregas del documento del proyecto.
El cierre comprende controlador Mamdani, exportación FIS, réplica scikit-fuzzy,
paridad de diez entradas, nodo ROS a 0,2 s, agente Gym y discretización normalizada,
cuatro escenarios específicos y veinte aleatorios, rediseño y tabla antes/después,
evidencia DQN de 300 episodios, reporte de dos páginas y demostración reproducible.

Los lotes comparables definitivos son `evaluacion/v1_validado` y
`evaluacion/v2_validado`. Ambos usan la misma comprobación de un retorno
aislado corto frente a sus dos vecinos. El criterio no cambia el umbral
de 0,13 m; su diagnóstico y pruebas se conservan. La captura `evaluacion/v1`
anterior se archiva como preliminar y no se mezcla con la comparación.

Se evaluarán 24 casos antes y 24 después con semilla 4200. Se mantendrán física,
ruido y condiciones entre versiones. Se usa localización simulada idealizada con
ruido de posición/yaw, declarada antes de medir, para aislar el control difuso de
la deriva de ruedas de 0,3–1,0 m detectada en A*. No se presenta como localización
de encoders ni como prueba del robot real. La configuración general por defecto
permanece en ruedas. La semilla final 4090 no se usa.

El rediseño conservará las tres entradas Mamdani; el seguimiento de borde añadirá
memoria temporal de esas mismas entradas y salidas. Se documentará por separado
del FIS y se verificará su secuencia MATLAB/Python. Los resultados desfavorables
permanecen en las tablas. Los errores de infraestructura se registran aparte.

Entregables preparados: FIS y fuentes MATLAB/Python, reglas y membresías, paridad,
CSV y gráficas de evaluación, reporte PDF de dos páginas, evidencia neuronal,
reproducción de demostración y guía de ejecución. No se publicará ni enviará a
terceros ni se crearán resultados de pruebas no ejecutadas.

## Cierre del lote

Se completaron las 48 ejecuciones y su auditoría. V1 logró 15/24 metas y V2,
14/24; en los veinte aleatorios ambas lograron 13/20. El rediseño no mejoró
el total y aumentó el indicador de estancamiento de 11 a 16 casos. Se conserva
V1 como referencia y V2 como propuesta experimental. El PDF tiene dos páginas
revisadas visualmente. La demostración contiene las 48 trazas verificadas y
su JavaScript pasó la comprobación de sintaxis; su apertura en el navegador
de verificación quedó bloqueada por la política de acceso a archivos locales.
