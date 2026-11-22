"""Auditoría independiente de registros exportados y reproducción de una jornada."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from simulacion import generate,simulate,CONFIGS

def main():
 base=Path(__file__).resolve().parent/'resultados'
 d=pd.read_csv(base/'clientes.csv');m=pd.read_csv(base/'replicas.csv')
 c=pd.read_csv(base/'conteos_tipo_replica.csv');params=json.loads((base/'parametros.json').read_text())
 n=params['replicas'];assert len(m)==n*7*2
 assert len(c)==n*7*2*8
 assert not d.duplicated(['mode','replica','scenario','id']).any()
 assert np.allclose(d['end']-d['start'],d.service,atol=2e-8)
 assert np.allclose(d['start']-d.arrival,d.wait,atol=2e-8)
 assert (d.wait>=0).all() and (d.arrival<=480).all()
 assert (m.arrivals==m.completed+m.pending).all()
 assert (m.pending==m.queued+m.in_service).all()
 keys=['mode','replica','scenario']
 for k,g in d.groupby(keys):
  row=m.set_index(keys).loc[k]
  assert len(g)==row.arrivals
  assert (g.end<=480).sum()==row.completed
  for cash,qq in g.groupby('cashier'):
   qq=qq.sort_values('arrival')
   assert (qq.start.to_numpy()[1:]>=qq.end.to_numpy()[:-1]-2e-8).all()
   op=CONFIGS[k[2]][cash-1]
   assert op=='mixto' or (qq.action==op).all()
   # Oráculo independiente: recurrencia de disponibilidad FIFO.
   free=0.
   for r in qq.itertuples():
    start=max(r.arrival,free)
    assert abs(start-r.start)<1e-6
    free=start+r.service
 # Demanda y servicios idénticos entre alternativas principales.
 q=d[d['mode']=='categorias']
 for _,g in q.groupby(['replica','id']):
  assert len(g)==7
  assert all(g[col].nunique()==1 for col in ['arrival','action','category','service'])
 # Recalcular una réplica completa desde semilla y comparar sus clientes.
 rows=simulate(generate(1,params['seed']),CONFIGS['2R2P'])
 actual=q[(q.replica==1)&(q.scenario=='2R2P')].sort_values('id')
 assert np.allclose(actual.end,[r['end'] for r in rows],atol=1e-8)
 print(f'OK: {len(m)} jornadas, {len(d)} registros de clientes y {len(c)} conteos por categoría.')
 print('OK: FIFO, especialización, tiempos, conservación, demanda común y reproducción desde semilla.')

if __name__=='__main__': main()
