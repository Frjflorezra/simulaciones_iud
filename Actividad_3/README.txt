ACTIVIDAD 3 — SOLUCIÓN DE UN PROBLEMA BANCARIO

Abrir primero informe_bancario.pdf. El informe también se incluye en HTML.

REPRODUCIR
1. Instalar Python 3.10 o superior.
2. python -m pip install -r requirements.txt
3. python -m unittest -v test_simulacion
4. python simulacion.py --replicas 30 --seed 20261122
5. python verificar_resultados.py
6. python generar_informe.py

No se requiere SimPy: el calendario de eventos se implementa con heapq.
Los archivos se generan junto al programa, sin depender del directorio actual.
Semilla 20261122, réplicas 1 a 30, cuatro flujos aleatorios por réplica.
Versión exacta del entorno numérico en resultados/parametros.json.

CONTENIDO
simulacion.py: demanda, eventos, estadísticas, intervalos y gráficas.
test_simulacion.py: pruebas deterministas y validación contra M/M/1.
verificar_resultados.py: auditoría de conteos, tiempos, orden de atención y reproducibilidad.
generar_informe.py: construye PDF y HTML a partir de los resultados.
resultados/clientes.csv: todos los clientes, incluidas salidas posteriores al cierre.
resultados/replicas.csv: indicadores de cada día, modelo y configuración.
resultados/conteos_tipo_replica.csv: llegados, finalizados y pendientes por categoría.
resultados/promedios_por_tipo.csv: medias diarias por categoría y configuración.
resultados/cajeros_replica.csv y cajeros_promedios.csv: detalle por cajero.
resultados/resumen.csv: media, desviación e IC del 95 % entre réplicas.
resultados/comparaciones_pareadas.csv: diferencias de espera A menos B.
resultados/estabilidad.csv: cargas teóricas y aproximación M/M/1.
graficas/: cuatro gráficas PNG.
materiales/: cinco recursos didácticos del curso.

DICCIONARIO
mode: categorias (modelo principal) o mm1 (aproximación agregada).
scenario: M mixtos, R retiros, P pagos; p. ej. 1R2P = un retiro y dos pagos.
arrival/start/end/service/wait/system: minutos desde apertura o duración.
category en clientes.csv: 0 rápido, 1 normal, 2 lento, 3 muy lento.
cashier: número desde 1; el orden se declara en parametros.json.
arrivals: llegados hasta 480; completed: fin de servicio <=480.
in_service: en servicio a 480; queued: esperando a 480; pending: suma de ambos.
wait/service/system: medias de todos los llegados, tras vaciar las colas.
wait_completed/started: medias de quienes terminaron/iniciaron antes de 480.
p95_wait: percentil 95 de espera dentro de cada réplica; el resumen promedia esos percentiles.
fraction_wait_gt5: proporción de llegados con espera mayor que cinco minutos.
Lq/L: número medio temporal en cola/sistema dentro de [0,480].
utilization: ocupación durante [0,480], dividida por 480 y número de cajeros.
overtime: minutos después de 480 hasta terminar a todos los llegados (mínimo cero).
Los CSV usan coma como delimitador, punto decimal y UTF-8 con BOM.

DECISIONES IMPORTANTES
Cada cajero tiene cola FIFO propia; asignación uniforme a compatibles, sin cambio de cola.
Llegadas del modelo principal siguen el código del laboratorio: primero categoría,
después interarribo exponencial con su media. No es un M/M/1 exacto.
El control mm1 reemplaza medias condicionadas por medias agregadas para obtener
cajeros M/M/1 independientes mediante partición aleatoria de llegadas Poisson.
No se inventaron costos ni una meta oficial de espera; cinco minutos es solo una referencia ilustrativa.
La cuarta unidad se modela como una caja adicional con las mismas condiciones de atención.
No se modela específicamente un cajero electrónico: para evaluar un ATM real se requieren
sus tiempos de operación y las transacciones que admite.

MATERIALES REVISADOS
Enunciado «Solución de un problema bancario», tablas 1 y 2 de la actividad.
Los cinco recursos didácticos del curso se revisaron localmente.
Las presentaciones contienen diapositivas como imágenes, revisadas visualmente.
