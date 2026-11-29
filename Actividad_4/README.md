# Pago de parqueadero Supercentro

Simulación de tres filas FIFO independientes y comparación con dos y cuatro cajeros. La mezcla de tiempos de servicio exponenciales da un modelo M/G/1 por cajero; se incluye una referencia M/M/1 y una comprobación analítica M/G/1.

## Ejecutar

```powershell
py -m pip install -r requirements.txt
py simulacion_parqueadero.py
py verificar.py
py generar_informe.py
```

Abrir `Florez_Francisco_problemaParqueadero.docx`. El archivo de Word y las figuras se generan a partir de `resultados/resumen.json`. El modelo usa semilla fija 20261129 y no requiere SimPy. `resultados/replicas.csv` conserva los valores antes y después del descarte; `cajeros.csv` y `tipos.csv` detallan las 30 réplicas.

El 55 % conjunto se divide en 27,5 % lentos y 27,5 % muy lentos. Se toma la media ponderada de los cuatro intervalos de llegada como intervalo medio del flujo Poisson total (4,65 min), porque cuatro medias de llegada por clase y porcentajes fijos no pueden imponerse simultáneamente a un mismo flujo Poisson. La proporción se asigna independientemente a cada llegada. Los valores son supuestos de modelación que podrían contrastarse con datos observados en una aplicación operativa.

El umbral de decisión propuesto es espera media máxima de cinco minutos y percentil 90 máximo de diez minutos; no representa un estándar oficial del centro comercial.

## Sustentación en video

1. Presentar el problema, la tabla de entrada y los supuestos de porcentajes y llegadas.
2. Mostrar `01_estabilizacion.png`, explicar las 12 corridas piloto, el descarte de 2500 llegadas y el criterio de precisión que seleccionó 30 réplicas.
3. Mostrar `03_escenarios.png`, contrastar dos, tres y cuatro cajeros, y leer los intervalos de confianza.
4. Mostrar `04_calibracion.png` y `05_verificacion_validacion.png`, ejecutar `py verificar.py` y explicar la diferencia M/M/1 frente a la mezcla M/G/1.
5. Mostrar `02_antes_despues.png` y cerrar con la decisión y la limitación de datos reales.

No se ha grabado ni subido un video ni se ha creado un repositorio remoto; estos pasos requieren la grabación y publicación por parte del estudiante.
