"""Genera informe PDF y HTML desde los CSV verificados, sin recalcular la simulación."""
from pathlib import Path
import io,json,base64,argparse,html
import pandas as pd
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter

BASE=Path(__file__).resolve().parent
def read(n): return pd.read_csv(BASE/'resultados'/n)
daily=read('replicas.csv'); daily=daily[daily['mode']=='categorias']
summary=read('resumen.csv'); counts=read('conteos_tipo_replica.csv'); counts=counts[counts['mode']=='categorias']
customers=read('clientes.csv'); customers=customers[customers['mode']=='categorias']
cash=read('cajeros_promedios.csv');cash=cash[cash['mode']=='categorias']
theory=read('estabilidad.csv'); pairs=read('comparaciones_pareadas.csv')
meta=json.loads((BASE/'resultados/parametros.json').read_text(encoding='utf-8'))
N=meta['replicas']; names=list(meta['configs']); cats=['Rápido','Normal','Lento','Muy lento']
def f(x,d=2): return f'{float(x):.{d}f}'.replace('.',',')
def stat(sc,metric,mode='categorias'):
 return summary[(summary['mode']==mode)&(summary.scenario==sc)&(summary.metric==metric)].iloc[0]
def mean(sc,metric,mode='categorias'): return stat(sc,metric,mode)['mean']
def interval(row): return f(row.ci_low)+' a '+f(row.ci_high)
def delta(a,b): return pairs[(pairs['mode']=='categorias')&(pairs.comparison==a+' - '+b)].iloc[0]

styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyES',fontName='Helvetica',fontSize=10.4,leading=14.1,spaceAfter=8))
styles.add(ParagraphStyle(name='SmallES',fontName='Helvetica',fontSize=8.6,leading=11.2,spaceAfter=6))
styles.add(ParagraphStyle(name='TableES',fontName='Helvetica',fontSize=8.3,leading=10.5))
styles.add(ParagraphStyle(name='TableHeadES',fontName='Helvetica-Bold',fontSize=8.3,leading=10.5,textColor=colors.white))
styles['Title'].fontName='Helvetica-Bold';styles['Title'].fontSize=25;styles['Title'].leading=29;styles['Title'].alignment=0
for k in ['Title','Heading1','Heading2']: styles[k].textColor=colors.black
styles['Heading1'].fontSize=17;styles['Heading1'].leading=21
styles['Heading2'].fontSize=12;styles['Heading2'].leading=15
story=[];web=[]
def h(text,level=1):
 story.append(Paragraph(text,styles['Heading'+str(level)]));web.append(f'<h{level+1}>{text}</h{level+1}>')
def p(text,small=False):
 story.append(Paragraph(text,styles['SmallES' if small else 'BodyES']));web.append('<p>'+text+'</p>')
def page(): story.append(PageBreak());web.append('<hr>')
def table(headers,rows,widths=None,compact=False):
 content=[[Paragraph(str(x),styles['TableHeadES']) for x in headers]]+[[Paragraph(str(x),styles['TableES']) for x in r] for r in rows]
 t=Table(content,colWidths=widths or [504/len(headers)]*len(headers),repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#28536B')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F0F4F6')]),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#D9D9D9')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),3 if compact else 6),('BOTTOMPADDING',(0,0),(-1,-1),3 if compact else 6)]))
 story.extend([t,Spacer(1,10)])
 web.append('<table><thead><tr>'+''.join('<th>'+str(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table>')
def graph(name,caption):
 data=(BASE/'graficas'/name).read_bytes()
 from reportlab.lib.utils import ImageReader
 w,hh=ImageReader(io.BytesIO(data)).getSize()
 story.append(Image(io.BytesIO(data),width=504,height=504*hh/w));p(caption,True)
 web.append('<img src="data:image/png;base64,'+base64.b64encode(data).decode()+'">')

story.append(Paragraph('Solución de un problema bancario',styles['Title']))
web.append('<h1>Solución de un problema bancario</h1>')
p('Actividad académica de teoría de colas · 22 de noviembre de 2026')
h('Introducción')
p('El Banco de Colombia dispone de tres cajeros para retiros y consignaciones o pagos. El propósito de este estudio es comparar su organización, medir la espera de los usuarios y valorar la incorporación de una cuarta caja. El 70 % de las operaciones corresponde a retiros y el 30 % a pagos; sin embargo, la mayor duración de los pagos obliga a considerar la carga de trabajo y no solo el número de clientes.')
p(f'Se ejecutaron {N} réplicas independientes de ocho horas para siete configuraciones, con una segunda serie de control M/M/1: {N*14} jornadas simuladas en total. Se conservaron las probabilidades y las medias originales en el modelo principal. La simulación utiliza eventos discretos, una cola FIFO por cajero y la misma demanda entre alternativas.')
p(f'Con tres cajeros, las cajas mixtas obtuvieron la menor espera media observada: <b>{f(mean("3M","wait"))} minutos</b>. Si se exige exclusividad, se recomienda <b>dos cajeros para retiros y uno para pagos</b> para reducir la espera global, aunque los pagos sufren mayor demora. Con cuatro cajas, la distribución de <b>dos para cada operación</b> alcanzó {f(mean("2R2P","wait"))} minutos y mejoró el equilibrio entre operaciones.')
h('Alcance de la decisión',2)
p('Todas las configuraciones son estables bajo la interpretación de llegadas adoptada. Por ello, una cuarta caja no es indispensable para evitar un crecimiento sostenido de las colas. Sí reduce la espera, pero el enunciado no establece costos ni un tiempo máximo aceptable: no puede demostrarse que sea una inversión económicamente necesaria.')
table(['Código','Configuración'],[[n,', '.join(f'{v.count(op)} '+{'mixto':'mixtos','retiro':'retiros','pago':'pagos'}[op] for op in dict.fromkeys(v))] for n,v in meta['configs'].items()],[75,429])
p('R = retiros; P = consignaciones o pagos; M = atención mixta. Cada caja mantiene su propia cola. Fuente de todas las tablas y gráficas de resultados: ejecución reproducible incluida en esta entrega.',True)

page();h('Metodología')
h('Datos del enunciado',2)
rows=[]
for a in ['retiro','pago']:
 for k,c in enumerate(cats): rows.append([a.capitalize(),c,f(meta['probabilities'][a][k]),str(meta['arrival_means'][a][k]),str(meta['service_means'][a][k])])
table(['Operación','Usuario','Probabilidad condicional','Media entre llegadas min','Media de servicio min'],rows,[72,86,112,117,117])
p('Las probabilidades por categoría suman uno dentro de cada operación. La probabilidad conjunta es 0,70 por la probabilidad de retiro de su categoría, o 0,30 por la de pago. No se utiliza cada fila como un flujo Poisson independiente: esa lectura alteraría la proporción de operaciones y la composición de usuarios.')
h('Interpretación de las llegadas',2)
p('Se sigue la secuencia del código del laboratorio: primero se selecciona la operación y la categoría del próximo cliente; después se genera su tiempo entre llegadas con la media de esa fila. Se acumulan esos intervalos hasta 480 minutos. La primera llegada ocurre después de un intervalo aleatorio; no se introduce un cliente artificial en el minuto cero.')
p('<b>E[A | retiro]</b> = 0,23(1) + 0,40(2) + 0,17(3) + 0,20(3) = 2,14 min.<br/><b>E[A | pago]</b> = 0,10(1) + 0,20(2) + 0,30(3) + 0,40(4) = 3,00 min.<br/><b>E[A]</b> = 0,70(2,14) + 0,30(3,00) = 2,398 min.<br/><b>Tasa total</b> = 1 / 2,398 = 0,417014 clientes/min; aproximadamente 200,17 clientes por ocho horas en el cálculo de largo plazo.')
p('<b>E[S | retiro]</b> = 2,34 min; <b>E[S | pago]</b> = 5,20 min.<br/><b>E[S]</b> = 0,70(2,34) + 0,30(5,20) = 3,198 min. La carga total ofrecida es 1,3336 cajeros equivalentes. Retiros aportan 0,6831 y pagos 0,6505: sus cargas son similares aunque sus volúmenes difieren.')

page();h('Supuestos y representación del sistema')
p('<b>Colas y asignación.</b> Cada cliente se asigna uniformemente a una caja compatible, sin mirar la longitud de las colas. Permanece en esa cola FIFO hasta terminar. No hay prioridades, abandonos, capacidad máxima ni traslado entre cajas. Son recursos separados; en el modelo principal sus entradas no son procesos Poisson independientes, pues proceden de una demanda común no Poisson.')
p('<b>Velocidad de atención.</b> “Inmediata” se interpreta como ausencia de tiempo adicional de preparación o desplazamiento. El servicio dura lo indicado por la distribución exponencial de cada categoría. Interpretar literalmente duración cero contradiría la tabla. Todos los cajeros tienen la misma capacidad para una misma clase de operación.')
p('<b>Apertura y cierre.</b> Cada réplica empieza vacía. Se admiten clientes hasta el minuto 480 y luego se dejan terminar los pendientes sin nuevas llegadas. Las ocho horas delimitan la recepción y los indicadores temporales. El vaciado posterior sirve para medir la espera completa de todos los llegados, sin excluir los clientes que esperan más. No hay calentamiento porque se estudia una jornada que abre vacía.')
h('Diferencia respecto a M M 1',2)
p('Una mezcla de exponenciales con medias distintas no es una sola exponencial. Además, la categoría relaciona el intervalo previo a la llegada con el servicio posterior. El modelo principal es un sistema de colas de un servidor con entradas y servicios por categorías, no un M/M/1 exacto ni un M/G/1 con independencia garantizada. Las fórmulas cerradas de espera M/M/1 se reservan para el control agregado [2].')
p('El control usa interarribos Exp(media 2,398) independientes de las marcas. Para cajas exclusivas, el servicio es Exp(media 2,34) o Exp(media 5,20); para mixtas es Exp(media 3,198), independiente de la categoría. La partición aleatoria de llegadas Poisson produce entradas independientes por cajero. Esta aproximación conserva medias y proporciones, pero elimina la heterogeneidad de las filas; no reemplaza el resultado principal.')
h('Algoritmo y aleatoriedad',2)
p(f'Se utiliza un calendario ordenado de llegadas y salidas. Una salida libera el cajero y comienza el servicio del primer cliente de su cola. En empates se procesa primero la salida. La semilla base es {meta["seed"]}; SeedSequence combina la semilla con el número de réplica y crea cuatro flujos independientes para marcas, llegadas, servicios y asignación. Se reutilizan clientes, necesidades de servicio y números de asignación entre configuraciones. Las réplicas son independientes entre sí; las alternativas de una misma réplica están emparejadas.')

page();h('Indicadores y verificación')
table(['Indicador','Definición y población'],[
 ['Servicio S','Fin menos inicio de atención; no incluye espera.'],['Espera Wq','Inicio menos llegada; promedio de todos los llegados, tras vaciar.'],['Tiempo total W','Fin menos llegada; W = Wq + S.'],['Atendidos al cierre','Fin de servicio menor o igual a 480; se distinguen de iniciados.'],['Pendientes','Llegados menos finalizados; esperando más en servicio a 480.'],['Lq y L','Área bajo número en cola o sistema, dividida por 480.'],['Utilización','Tiempo ocupado dentro de las ocho horas dividido por 480 por cajero.'],['P95 de espera','Percentil 95 por jornada; se informa su promedio entre jornadas.'],['Tiempo adicional','Máximo entre cero y última salida menos 480.']],[112,392])
p(f'Cada indicador diario se resume mediante media, desviación estándar e intervalo de confianza del 95 %: media ± t(0,975; {N-1}) × desviación / raíz({N}). La unidad de inferencia es la réplica, no cada cliente. Las diferencias de espera entre configuraciones se analizan por pares dentro del mismo día. Los intervalos son individuales y exploratorios, sin corrección por comparaciones múltiples.')
p('Las medias de servicio por cajero se calculan adicionalmente agrupando todos sus clientes, sin segregar las categorías, para responder al primer punto. Las medias generales de espera dan igual peso a cada día. Ambas formas de promediar se etiquetan y pueden diferir ligeramente.')
h('Controles del programa',2)
p('Se verificaron cuatro pruebas: una secuencia FIFO con tiempos conocidos y corte al cierre; reproducción de la demanda y compatibilidad de cajeros; una cola M/M/1 de 200 000 clientes con descarte de los primeros 10 000, contrastada con Wq = 1 minuto; y la carga teórica. En todas las jornadas se comprobaron conservación de clientes, utilización entre cero y uno y la identidad temporal L = Lq + número de cajas × utilización media.')
p('En el ejemplo determinista, tres clientes llegan a los minutos 1, 2 y 4, con servicios de 4, 3 y 2 minutos. Sus inicios son 1, 5 y 8; sus salidas, 5, 8 y 10. Al minuto 6 hay uno finalizado, uno en servicio y uno en cola. Esto verifica que iniciar un servicio no equivale a terminarlo.')
p('No se impone Lq = tasa observada × espera completa en una ventana truncada: la espera completa puede continuar después de 480. Se integran directamente las áreas recortadas al horizonte. El código del laboratorio se usa como referencia conceptual; se corrigen su cola compartida y su registro de “atendidos” al inicio del servicio.',True)

page();h('Estabilidad y control M M 1')
p('Para cada caja, la carga es rho = tasa asignada × media del servicio. En una operación con varias cajas, la tasa se divide uniformemente entre ellas. Se exige rho menor que uno en cada caja, no solo en el promedio global. Este balance de trabajo también es pertinente para el modelo por categorías, aunque no determina por sí solo la espera [2].')
rows=[]
for n in names:
 t=theory[theory.scenario==n]
 loads='; '.join(op+': '+f(g.rho.iloc[0],3) for op,g in t.groupby('operation',sort=False))
 weighted=sum(r.arrival_rate*r.mm1_wait for r in t.itertuples())/(1/2.398)
 rows.append([n,loads,f(t.demand_multiplier_limit.min(),2),f(weighted),f(mean(n,'wait','mm1'))])
table(['Modelo','Carga por caja','Límite factor demanda','Wq M/M/1 teórico','Wq control simulado'],rows,[48,176,86,97,97])
p('El factor límite es 1 / máxima carga. Al alcanzarlo, alguna caja llega a rho = 1; se requiere un factor estrictamente menor para estabilidad. La teoría M/M/1 calcula Wq = rho × E[S] / (1 − rho), ponderado por las tasas de cada caja. La columna simulada corresponde a jornadas que empiezan vacías, por lo que no tiene que coincidir exactamente con el estado estacionario.')
p('Los tres modelos de tres cajas son estables. En 1R2P, el cuello de botella está en retiros; en 2R1P, en pagos. Con 2R2P las cargas quedan cerca de 0,342 y 0,325 por caja. Agregar capacidad a una operación que ya tiene holgura no resuelve la espera de la otra.')
h('Sensibilidad a la simplificación',2)
p(f'En tres cajas mixtas, el control agregado produjo {f(mean("3M","wait","mm1"))} minutos frente a {f(mean("3M","wait"))} con las categorías originales. El control subestima aquí la espera observada en el modelo detallado. La preferencia entre 4M y 2R2P cambia levemente en el control: {f(mean("4M","wait","mm1"))} frente a {f(mean("2R2P","wait","mm1"))} minutos; su diferencia pareada incluye cero. La superioridad de 2R2P debe, por tanto, interpretarse dentro del modelo principal y su política de asignación.')

page();h('Resultados de las configuraciones')
table(['Modelo','Espera min','IC 95 %','Sistema min','Lq','Ocupación'],[[n,f(mean(n,'wait')),interval(stat(n,'wait')),f(mean(n,'system')),f(mean(n,'Lq')),f(100*mean(n,'utilization'))+' %'] for n in names],[52,75,120,90,70,97])
graph('espera_comparada.png',f'Figura 1. Media de espera de todos los llegados y su intervalo entre {N} réplicas. El servicio medio diario es {f(mean("3M","service"))} min y es idéntico entre configuraciones principales, al conservar los mismos clientes.')
p(f'La diferencia 1R2P menos 2R1P fue {f(delta("1R2P","2R1P")["mean"])} min, con IC de {interval(delta("1R2P","2R1P"))}. Esto favorece 2R1P para la espera media global bajo las condiciones simuladas. La diferencia 3M menos 2R1P fue {f(delta("3M","2R1P")["mean"])} min, con IC de {interval(delta("3M","2R1P"))}; al incluir cero, no se afirma superioridad concluyente de 3M frente a 2R1P.')
p('Los resultados describen el reparto aleatorio entre colas independientes. Una cola única o la elección de la cola más corta constituyen políticas distintas y no fueron evaluadas; no se trasladan automáticamente estas conclusiones a ellas.',True)

page();h('Usuarios por operación y categoría')
operation=customers.groupby(['scenario','replica','action']).wait.mean().groupby(['scenario','action']).mean().unstack()
table(['Modelo','Espera retiros min','Espera pagos min','Finalizados al cierre','Pendientes'],[[n,f(operation.loc[n,'retiro']),f(operation.loc[n,'pago']),f(mean(n,'completed')),f(mean(n,'pending'))] for n in names],[64,108,108,119,105])
p(f'La demanda media fue {f(mean("3M","arrivals"))} clientes por día: {f(counts[(counts.scenario=="3M")&(counts.action=="retiro")].arrivals.sum()/N)} retiros y {f(counts[(counts.scenario=="3M")&(counts.action=="pago")].arrivals.sum()/N)} pagos. Las diferencias con el cálculo de largo plazo reflejan variabilidad y el cierre finito. El diseño emparejado mantiene exactamente la misma demanda en todos los escenarios de cada réplica.')
avg=counts.groupby(['scenario','action','category'],sort=False)[['arrivals','completed','pending']].mean()
rows=[]
for a in ['retiro','pago']:
 for cat in cats:
  v=avg.loc[('3M',a,cat)]
  rows.append([a.capitalize()+' '+cat,f(v.arrivals)]+[f(avg.loc[(n,a,cat),'completed']) for n in ['3M','1R2P','2R1P','2R2P']])
table(['Tipo de usuario','Llegados todos','Final 3M','Final 1R2P','Final 2R1P','Final 2R2P'],rows,[149,71,71,71,71,71])
p('Las cantidades son promedios diarios en la totalidad de cajeros, no promedios por cajero. El anexo A muestra los llegados de las ocho categorías en cada réplica. El archivo conteos_tipo_replica.csv contiene, para las siete configuraciones y los dos modelos, llegados, finalizados y pendientes de cada categoría y día.')

page();h('Cajeros con menor y mayor atención')
p('Atención se define primero como duración del servicio. La tabla agrega todos los tipos de clientes de cada cajero. Se muestra también el tiempo total en el sistema para evitar confundir capacidad de atención con tiempo de espera.')
rows=[]
for n in names:
 c=cash[cash.scenario==n]
 lo=c.loc[c.service.idxmin()];hi=c.loc[c.service.idxmax()]
 rows.append([n,'C'+str(int(lo.cashier))+' / '+f(lo.service),'C'+str(int(hi.cashier))+' / '+f(hi.service)])
table(['Modelo','Menor servicio cajero / min','Mayor servicio cajero / min'],rows,[64,220,220])
rows=[]
for n in ['3M','1R2P','2R1P','2R2P']:
 for r in cash[cash.scenario==n].sort_values('cashier').itertuples():
  rows.append([n,'C'+str(r.cashier),meta['configs'][n][r.cashier-1],str(r.n),f(r.service),f(r.wait),f(r.system)])
table(['Modelo','Caja','Operación','Clientes','Servicio','Espera','Sistema'],rows,[55,45,91,70,81,81,81],compact=True)
p('Tiempos en minutos; clientes acumulados en las 30 jornadas, incluyendo los finalizados durante el vaciado posterior. Los cajeros de pagos muestran servicios mayores porque atienden operaciones más largas. Las diferencias entre cajeros mixtos se deben a la muestra aleatoria: el modelo no asigna habilidades ni velocidades personales distintas. No se puede concluir que un empleado sea intrínsecamente más rápido.',True)

page();h('Evaluación de una cuarta caja')
graph('espera_operacion.png','Figura 2. Promedio entre jornadas de la espera media por operación. La cuarta caja produce mejores resultados cuando alivia la operación congestionada.')
table(['Comparación A menos B','Reducción media min','IC 95 %'],[[a+' frente a '+b,f(delta(a,b)['mean']),interval(delta(a,b))] for a,b in [('3M','4M'),('1R2P','2R2P'),('2R1P','2R2P'),('4M','2R2P')]],[240,125,139])
p(f'Pasar de 2R1P a 2R2P disminuye la espera global {f(100*(1-mean("2R2P","wait")/mean("2R1P","wait")))} %. La espera de pagos pasa de {f(operation.loc["2R1P","pago"])} a {f(operation.loc["2R2P","pago"])} minutos, mientras retiros conserva {f(operation.loc["2R2P","retiro"])}. El promedio de percentiles 95 pasa de {f(mean("2R1P","p95_wait"))} a {f(mean("2R2P","p95_wait"))} minutos.')
p(f'Con una referencia ilustrativa de cinco minutos, la proporción diaria media de clientes que espera más de ese tiempo pasa de {f(100*mean("2R1P","fraction_wait_gt5"))} % a {f(100*mean("2R2P","fraction_wait_gt5"))} %. Cinco minutos no es un compromiso oficial del banco. Aun con cuatro cajas no se garantiza atención sin demora para todos los clientes.')
p('Recomendación condicionada: conservar tres mixtas si no se exige exclusividad y no existe una meta más estricta; si se exige exclusividad, usar 2R1P y vigilar los pagos. Si la prioridad es reducir la demora en ambas operaciones y hay presupuesto, preferir 2R2P. Para una decisión económica faltan el costo diario de la caja y el valor atribuido a los minutos de espera ahorrados.')

page();h('Variación entre réplicas y cierre')
graph('espera_replicas.png','Figura 3. Las jornadas presentan fluctuaciones aun con parámetros constantes. La recomendación utiliza las 30 réplicas, no una sola corrida favorable.')
graph('atendidos_pendientes.png','Figura 4. Finalizados y pendientes dentro de las ocho horas. Los pendientes se terminan después del cierre únicamente para medir su espera completa.')
p(f'El tiempo adicional medio es {f(mean("3M","overtime"))} min en 3M, {f(mean("1R2P","overtime"))} en 1R2P, {f(mean("2R1P","overtime"))} en 2R1P y {f(mean("2R2P","overtime"))} en 2R2P. No representa horas pagadas estimadas ni un horario autorizado; es el vaciado requerido por el modelo.',True)

page();h('Conclusiones')
extremes=[]
for n in ['3M','1R2P','2R1P']:
 c=cash[cash.scenario==n];lo=c.loc[c.service.idxmin()];hi=c.loc[c.service.idxmax()]
 extremes.append(f'En {n}, el menor servicio observado fue C{int(lo.cashier)}, con {f(lo.service)} min, y el mayor C{int(hi.cashier)}, con {f(hi.service)} min.')
p('<b>1. Menor y mayor tiempo de atención.</b> '+' '.join(extremes)+' Son comparaciones muestrales influidas por la operación atendida, no medidas de habilidad individual.')
p(f'<b>2. Promedio de usuarios de cada tipo.</b> Se registraron {f(mean("3M","arrivals"))} llegados por día, con {f(counts[(counts.scenario=="3M")&(counts.action=="retiro")].arrivals.sum()/N)} retiros y {f(counts[(counts.scenario=="3M")&(counts.action=="pago")].arrivals.sum()/N)} pagos. La tabla de usuarios desglosa las ocho categorías y la cantidad efectivamente finalizada por configuración. No se dividieron los totales entre cajeros para responder este punto.')
p('<b>3. Cantidades por réplica y modelo con menos usuarios.</b> Las llegadas por categoría son idénticas entre configuraciones de una misma réplica: ninguna recibe menos demanda por diseño. Las diferencias aparecen en finalizados y pendientes al cierre. El anexo C identifica las configuraciones con menor promedio de finalizados por categoría; atender menos no se interpreta como una ventaja.')
p('<b>4. Necesidad de una cuarta caja.</b> No se requiere por estabilidad de la demanda base. La alternativa 2R2P reduce de forma consistente la espera respecto a las dos configuraciones exclusivas de tres cajas. Su conveniencia económica y la obligación de abrirla quedan condicionadas a costos y a un nivel de servicio que no fueron suministrados.')
p('<b>5. Distribución recomendada.</b> Si deben existir cajas exclusivas y solo hay tres, se proponen dos para retiros y una para pagos al priorizar la espera global; se reconoce la mayor demora de pagos. Con cuatro, se recomiendan dos para cada operación. Si se permite atención mixta, tres mixtas son una alternativa competitiva y equilibrada.')
h('Limitaciones y próximos datos necesarios',2)
p('La interpretación de llegadas condicionadas sigue el laboratorio, pero el enunciado no define inequívocamente un proceso global. La asignación uniforme, la apertura vacía, la ausencia de abandonos y la homogeneidad diaria son supuestos. Una política de cola única, llegadas por franja horaria o diferencias reales entre empleados requieren otro estudio. La aproximación M/M/1 muestra que parte de la clasificación depende de conservar la heterogeneidad. Las comparaciones son exploratorias y no establecen causalidad en un banco real.')
p('Para aplicar la recomendación se deben registrar horas de llegada, inicio y fin de servicio, operación, categoría, cambios de cola y abandonos; además, definir objetivos de espera y costos. El informe responde a los cinco puntos del enunciado de la actividad.')

page();h('Anexo A Llegadas de las ocho categorías')
p('Misma demanda para todos los modelos principales dentro de cada réplica. R y P indican operación; Ráp, Nor, Len y ML indican rápido, normal, lento y muy lento.',True)
ac=counts[counts.scenario=='3M'];rows=[]
for rep in range(1,N+1):
 vals=[int(ac[(ac.replica==rep)&(ac.action==a)&(ac.category==c)].arrivals.iloc[0]) for a in ['retiro','pago'] for c in cats]
 rows.append([str(rep)]+list(map(str,vals))+[str(sum(vals))])
table(['Rep','R Ráp','R Nor','R Len','R ML','P Ráp','P Nor','P Len','P ML','Total'],rows,[36]+[51]*8+[60],compact=True)
p('Los conteos esperados de largo plazo son aproximadamente 32,23; 56,05; 23,82; 28,02 retiros y 6,01; 12,01; 18,02; 24,02 pagos por día. No tienen que coincidir exactamente con la media de 30 días que empiezan vacíos.',True)

page();h('Anexo B Finalizados por operación y réplica')
p('Clientes cuyo servicio terminó antes o en el minuto 480. Para el detalle de las ocho categorías y las siete configuraciones, consultar conteos_tipo_replica.csv.',True)
rows=[]
for rep in range(1,N+1):
 vals=[int(counts[(counts.replica==rep)&(counts.scenario==n)&(counts.action==a)].completed.sum()) for n in ['3M','1R2P','2R1P','2R2P'] for a in ['retiro','pago']]
 rows.append([str(rep)]+list(map(str,vals)))
table(['Rep','3M R','3M P','1R2P R','1R2P P','2R1P R','2R1P P','2R2P R','2R2P P'],rows,[40]+[58]*8,compact=True)
p('La suma de finalizados puede ser menor que las llegadas del anexo A. La diferencia permanece en servicio o en cola al cierre. No hay pérdida de clientes ni rechazo: todos completan posteriormente durante el vaciado.',True)

page();h('Anexo C Mínimos de usuarios y trazabilidad')
rows=[]
for a in ['retiro','pago']:
 for cat in cats:
  z=counts[(counts.action==a)&(counts.category==cat)].groupby('scenario').completed.mean();low=z.min()
  s=ac[(ac.action==a)&(ac.category==cat)];v=s.arrivals.min();reps=', '.join(map(str,s[s.arrivals==v].replica.tolist()))
  rows.append([a.capitalize()+' '+cat,', '.join(z[z==low].index),f(low),str(v)+' / '+reps])
table(['Tipo','Menor promedio finalizado modelos','Promedio','Mínimo llegados / réplicas'],rows,[126,176,72,130])
p('Los empates de llegadas se extienden a todas las configuraciones. El “modelo con menor cantidad” se define aquí por la media de finalizados al cierre por categoría, no como un modelo con menor demanda. Las tablas completas permiten comprobar también cualquier réplica individual.')
h('Fuentes y materiales consultados',2)
p('[1] Material de la actividad académica “Solución de un problema bancario”, tablas 1 y 2, sin fecha declarada. Incluye las probabilidades de usuarios, las medias de llegada y servicio y las cinco preguntas del ejercicio.',True)
p('[2] Adan, I. y Resing, J. (2002). <i>Queueing Theory</i>. Eindhoven University of Technology, capítulos 3, 4 y 7, pp. 23–34 y 59–68. Consulta: 22 de noviembre de 2026. <link href="https://classes.engineering.wustl.edu/cse538-online/images/0/0f/Adan_and_Resing_Queueing_Theory.pdf" color="#28536B">Documento universitario de teoría de colas</link>. Se utiliza para fundamentar los supuestos exponenciales y distinguir servicio general; las cifras bancarias provienen del enunciado, no de esta referencia.',True)
p('[3] Recursos didácticos del curso, sin fecha declarada: <i>Laboratorio - Problema Bancario.html</i>; <i>Semana 6 - Teoría de Colas.html</i>; <i>Queueing_System_Modeling.pptx</i>; <i>The_Queueing_Blueprint.pptx</i>; <i>infografia.png</i>. Se revisaron las explicaciones, el código de ejemplo y las diapositivas como imágenes. Se conservan copias en materiales/.',True)
h('Reproducción y archivos de respaldo',2)
p('Instalar requirements.txt; ejecutar <font face="Courier">python -m unittest -v test_simulacion</font>, luego <font face="Courier">python simulacion.py --replicas 30 --seed 20261122</font> y <font face="Courier">python generar_informe.py</font>. El README contiene el diccionario completo de columnas. La versión del entorno y los parámetros están en resultados/parametros.json.',True)
p('Los resultados incluyen registros individuales, indicadores por réplica, conteos por tipo, estadísticas de cada cajero, intervalos de confianza, diferencias pareadas, estabilidad y cuatro gráficas PNG. El informe HTML contiene las mismas tablas y gráficas para consulta digital. Las conclusiones corresponden a la ejecución de 30 réplicas con la semilla declarada.',True)

def footer(canvas,doc):
 canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#50616C'))
 canvas.drawString(54,32,'Actividad 3 · Simulación bancaria · 30 réplicas por configuración')
 canvas.drawRightString(558,32,str(doc.page))

def main():
 b=io.BytesIO();doc=SimpleDocTemplate(b,pagesize=letter,rightMargin=54,leftMargin=54,topMargin=43,bottomMargin=49,title='Solución de un problema bancario',author='')
 doc.build(story,onFirstPage=footer,onLaterPages=footer)
 htmltext='<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Solución de un problema bancario</title><style>body{font:17px/1.55 Georgia,serif;max-width:1050px;margin:40px auto;padding:0 25px;color:#18232a}h1,h2,h3{font-family:Arial,sans-serif}table{border-collapse:collapse;width:100%;margin:20px 0;font:14px/1.4 Arial}td,th{border:1px solid #d9d9d9;padding:8px}th{background:#28536b;color:white}tr:nth-child(even){background:#f0f4f6}img{max-width:100%}hr{border:0;border-top:1px solid #ddd;margin:36px 0}@media print{hr{break-after:page}}</style><body>'+''.join(web)+'</body></html>'
 files={'informe_bancario.pdf':b.getvalue(),'informe_bancario.html':htmltext.encode()}
 parser=argparse.ArgumentParser();parser.add_argument('--stdout-json',action='store_true');args=parser.parse_args()
 if args.stdout_json: print(json.dumps({n:base64.b64encode(v).decode() for n,v in files.items()}))
 else:
  for n,v in files.items(): (BASE/n).write_bytes(v)
  print('Informe PDF y HTML generados.')

if __name__=='__main__':main()
