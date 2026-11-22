"""Simulación bancaria reproducible. Python 3.10+, NumPy, pandas, SciPy y Matplotlib.
Ejecutar: python simulacion.py --replicas 30 --seed 20261122
Las salidas normales se guardan junto a este archivo. --stdout-zip permite transporte en memoria.
"""
from pathlib import Path
from collections import deque
import argparse, heapq, io, json, base64, zipfile, platform
import numpy as np
import pandas as pd
from scipy.stats import t as student

PROBS={'retiro':[.23,.40,.17,.20],'pago':[.10,.20,.30,.40]}
ARR={'retiro':[1,2,3,3],'pago':[1,2,3,4]}
SER={'retiro':[1,2,3,4],'pago':[3,3,5,7]}
CATS=['Rápido','Normal','Lento','Muy lento']
EA=2.398
ES={'retiro':2.34,'pago':5.2,'mixto':3.198}
CONFIGS={'3M':['mixto']*3,'1R2P':['retiro','pago','pago'],'2R1P':['retiro','retiro','pago'],
         '4M':['mixto']*4,'1R3P':['retiro','pago','pago','pago'],
         '2R2P':['retiro','retiro','pago','pago'],'3R1P':['retiro','retiro','retiro','pago']}

def generate(replica,seed=20261122,horizon=480,mode='categorias'):
    # Flujos separados impiden que una política de atención cambie la demanda.
    streams=np.random.SeedSequence([seed,replica]).spawn(4)
    marks,arrivals,services,routes=[np.random.default_rng(s) for s in streams]
    result=[]; now=0.
    while True:
        action='retiro' if marks.random()<.7 else 'pago'
        category=int(marks.choice(4,p=PROBS[action]))
        now+=float(arrivals.exponential(ARR[action][category] if mode=='categorias' else EA))
        if now>horizon: break
        # Conservar Exp(1) permite aplicar una media agregada en el control M/M/1.
        unit=float(services.exponential())
        result.append(dict(id=len(result),arrival=now,action=action,category=category,
                           service=unit*SER[action][category],unit_service=unit,route=float(routes.random())))
    return result

def simulate(demand,config,horizon=480,mode='categorias'):
    queues=[deque() for _ in config]; busy=[False]*len(config)
    records={}; events=[]
    for d in demand:
        if d['arrival']<=horizon: heapq.heappush(events,(d['arrival'],1,d['id'],dict(d)))
    def start(row,c,now):
        busy[c]=True
        service=row['service'] if mode=='categorias' else row['unit_service']*ES[config[c]]
        row.update(cashier=c+1,start=now,end=now+service,service=service,wait=now-row['arrival'])
        row['system']=row['wait']+service
        records[row['id']]=row
        heapq.heappush(events,(row['end'],0,row['id'],c))
    while events:
        now,kind,idx,payload=heapq.heappop(events)
        if kind==0:
            c=payload; busy[c]=False
            if queues[c]: start(queues[c].popleft(),c,now)
        else:
            row=payload
            eligible=[c for c,op in enumerate(config) if op in ['mixto',row['action']]]
            if not eligible: raise ValueError('No hay cajero compatible')
            c=eligible[min(int(row['route']*len(eligible)),len(eligible)-1)]
            if busy[c]: queues[c].append(row)
            else: start(row,c,now)
    return [records[i] for i in sorted(records)]

def summarize(rows,ncash,horizon=480):
    d=pd.DataFrame(rows)
    if d.empty: return dict(arrivals=0,completed=0,in_service=0,queued=0,pending=0)
    done=d.end<=horizon; started=d.start<=horizon
    busy=(np.minimum(d.end,horizon)-np.minimum(d.start,horizon)).sum()
    qarea=(np.minimum(d.start,horizon)-d.arrival).sum()
    return dict(arrivals=len(d),completed=int(done.sum()),in_service=int((started&~done).sum()),
                queued=int((~started).sum()),pending=int((~done).sum()),wait=float(d.wait.mean()),
                service=float(d.service.mean()),system=float(d.system.mean()),p95_wait=float(d.wait.quantile(.95)),
                fraction_wait_gt5=float((d.wait>5).mean()),wait_completed=float(d.loc[done,'wait'].mean()),
                wait_started=float(d.loc[started,'wait'].mean()),Lq=float(qarea/horizon),
                L=float((np.minimum(d.end,horizon)-d.arrival).sum()/horizon),
                utilization=float(busy/(ncash*horizon)),overtime=max(0.,float(d.end.max()-horizon)))

def theoretical(config):
    out=[]
    for c,op in enumerate(config,1):
        lam=(1 if op=='mixto' else (.7 if op=='retiro' else .3))/EA/config.count(op)
        rho=lam*ES[op]
        out.append(dict(cashier=c,operation=op,arrival_rate=lam,mean_service=ES[op],rho=rho,
                        stable=rho<1,mm1_wait=rho*ES[op]/(1-rho) if rho<1 else np.inf,
                        demand_multiplier_limit=1/rho))
    return out

def ci(values):
    x=np.asarray(values,float); x=x[np.isfinite(x)]
    mean=float(x.mean()); sd=float(x.std(ddof=1)) if len(x)>1 else 0.
    half=float(student.ppf(.975,len(x)-1)*sd/np.sqrt(len(x))) if len(x)>1 else 0.
    return dict(mean=mean,sd=sd,ci_low=mean-half,ci_high=mean+half,n=len(x))

def execute(replicas=30,seed=20261122):
    allrows=[]; daily=[]; counts=[]; cashier=[]; theory=[]
    for name,config in CONFIGS.items():
        theory.extend([dict(scenario=name,**r) for r in theoretical(config)])
    for mode in ['categorias','mm1']:
        for rep in range(1,replicas+1):
            demand=generate(rep,seed,mode=mode)
            for name,config in CONFIGS.items():
                rows=simulate(demand,config,mode=mode)
                meta=dict(mode=mode,replica=rep,scenario=name)
                m=summarize(rows,len(config)); daily.append(dict(**meta,**m))
                assert m['arrivals']==m['completed']+m['in_service']+m['queued']
                assert 0<=m['utilization']<=1
                assert abs(m['L']-m['Lq']-m['utilization']*len(config))<1e-9
                allrows.extend([dict(**meta,**r) for r in rows])
                for c,op in enumerate(config,1):
                    rr=[r for r in rows if r['cashier']==c]
                    cashier.append(dict(**meta,cashier=c,operation=op,**summarize(rr,1)))
                for action in PROBS:
                    for cat in range(4):
                        rr=[r for r in rows if r['action']==action and r['category']==cat]
                        counts.append(dict(**meta,action=action,category=CATS[cat],arrivals=len(rr),
                                           completed=sum(r['end']<=480 for r in rr),pending=sum(r['end']>480 for r in rr)))
    daily=pd.DataFrame(daily); counts=pd.DataFrame(counts); cashier=pd.DataFrame(cashier)
    summary=[]
    for (mode,name),group in daily.groupby(['mode','scenario'],sort=False):
        for metric in group.select_dtypes('number').columns.drop('replica'):
            summary.append(dict(mode=mode,scenario=name,metric=metric,**ci(group[metric])))
    pairs=[]
    for mode in ['categorias','mm1']:
        d=daily[daily['mode']==mode].pivot(index='replica',columns='scenario',values='wait')
        for a,b in [('1R2P','2R1P'),('3M','1R2P'),('3M','2R1P'),('3M','4M'),('1R2P','2R2P'),('2R1P','2R2P'),('4M','2R2P')]:
            pairs.append(dict(mode=mode,comparison=a+' - '+b,**ci(d[a]-d[b])))
    files={}
    def save_csv(name,frame): files['resultados/'+name]=frame.to_csv(index=False,float_format='%.9f').encode('utf-8-sig')
    save_csv('clientes.csv',pd.DataFrame(allrows));save_csv('replicas.csv',daily)
    save_csv('conteos_tipo_replica.csv',counts);save_csv('cajeros_replica.csv',cashier)
    save_csv('resumen.csv',pd.DataFrame(summary));save_csv('comparaciones_pareadas.csv',pd.DataFrame(pairs))
    save_csv('estabilidad.csv',pd.DataFrame(theory))
    av=counts.groupby(['mode','scenario','action','category'],sort=False)[['arrivals','completed','pending']].mean().reset_index()
    save_csv('promedios_por_tipo.csv',av)
    pooled=pd.DataFrame(allrows).groupby(['mode','scenario','cashier'],sort=False).agg(n=('id','size'),service=('service','mean'),wait=('wait','mean'),system=('system','mean')).reset_index()
    save_csv('cajeros_promedios.csv',pooled)
    meta=dict(seed=seed,replicas=replicas,horizon=480,mean_interarrival=EA,mean_service=ES,
              configs=CONFIGS,probabilities=PROBS,arrival_means=ARR,service_means=SER,python=platform.python_version(),
              numpy=np.__version__,pandas=pd.__version__,definition='Medias e IC entre días; espera de todos los llegados con vaciado; ocupación y Lq solo hasta 480 min.')
    files['resultados/parametros.json']=json.dumps(meta,ensure_ascii=False,indent=2).encode()
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    names=list(CONFIGS); colors=['#28536B']*3+['#28877A']*4
    def figsave(fig,name):
        b=io.BytesIO();fig.savefig(b,format='png',dpi=170,bbox_inches='tight');plt.close(fig);files['graficas/'+name+'.png']=b.getvalue()
    ss=pd.DataFrame(summary); ss=ss[(ss['mode']=='categorias')&(ss.metric=='wait')].set_index('scenario').loc[names]
    fig,ax=plt.subplots(figsize=(8,3.8));ax.bar(names,ss['mean'],color=colors,yerr=ss.ci_high-ss['mean'],capsize=4)
    ax.set(ylabel='Espera media (minutos)',title=f'Espera de los llegados en ocho horas · {replicas} réplicas')
    ax.text(.99,.97,'Barras de error: IC del 95 % entre días',ha='right',va='top',transform=ax.transAxes,fontsize=9)
    figsave(fig,'espera_comparada')
    frame=pd.DataFrame(allrows); frame=frame[frame['mode']=='categorias']
    group=frame.groupby(['scenario','replica','action']).wait.mean().groupby(['scenario','action']).mean().unstack().loc[names]
    fig,ax=plt.subplots(figsize=(8,3.8));group[['retiro','pago']].plot.bar(ax=ax,color=['#28536B','#D18C42'],rot=0)
    ax.set(ylabel='Espera media (minutos)',xlabel='',title='La espera depende de la operación');ax.legend(['Retiros','Pagos'])
    figsave(fig,'espera_operacion')
    fig,ax=plt.subplots(figsize=(8,3.8));d=daily[daily['mode']=='categorias']
    for name in ['3M','1R2P','2R1P','2R2P']: ax.plot(range(1,replicas+1),d[d.scenario==name].wait,marker='.',label=name)
    ax.set(xlabel='Réplica',ylabel='Espera media (minutos)',title='Variación entre jornadas');ax.legend(ncol=4)
    figsave(fig,'espera_replicas')
    fig,ax=plt.subplots(figsize=(8,3.8));idx=np.arange(len(names));means=d.groupby('scenario')[['completed','pending']].mean().loc[names]
    ax.bar(idx,means.completed,color='#28536B',label='Finalizados al cierre');ax.bar(idx,means.pending,bottom=means.completed,color='#D18C42',label='Pendientes')
    ax.set(xticks=idx,xticklabels=names,ylabel='Clientes por jornada',title='Misma demanda y distinto estado al cierre');ax.legend(loc='lower right')
    figsave(fig,'atendidos_pendientes')
    files['resultados/verificacion.txt']=('Controles en todas las réplicas: conservación de clientes, utilización en [0,1], L=Lq+cU.\n').encode()
    return files

def main():
    p=argparse.ArgumentParser();p.add_argument('--replicas',type=int,default=30);p.add_argument('--seed',type=int,default=20261122)
    p.add_argument('--stdout-zip',action='store_true');args=p.parse_args()
    if args.replicas<10: p.error('La actividad requiere al menos 10 réplicas')
    files=execute(args.replicas,args.seed)
    if args.stdout_zip:
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
            for name,content in files.items(): z.writestr(name,content)
        print(base64.b64encode(b.getvalue()).decode())
    else:
        base=Path(__file__).resolve().parent
        for name,content in files.items():
            dest=base/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(content)
        print(f'Resultados guardados en {base}; {args.replicas} réplicas por configuración y modelo.')

if __name__=='__main__': main()
