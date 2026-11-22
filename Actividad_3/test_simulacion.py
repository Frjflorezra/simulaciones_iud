import unittest
import numpy as np
from simulacion import simulate, generate, summarize, theoretical

class TestBanco(unittest.TestCase):
    def test_fifo_y_cierre(self):
        demand=[dict(id=i,arrival=a,service=s,action='retiro',category=0,route=0.1) for i,(a,s) in enumerate([(1,4),(2,3),(4,2)])]
        rows=simulate(demand,['retiro'],horizon=6)
        self.assertEqual([r['start'] for r in rows],[1,5,8])
        self.assertEqual([r['end'] for r in rows],[5,8,10])
        m=summarize(rows,1,6)
        self.assertEqual((m['arrivals'],m['completed'],m['in_service'],m['queued']),(3,1,1,1))
        self.assertAlmostEqual(m['Lq'],5/6)
        self.assertAlmostEqual(m['utilization'],5/6)
        self.assertAlmostEqual(m['wait'],7/3)

    def test_especializacion_y_demanda_comun(self):
        d=generate(4)
        self.assertEqual(d,generate(4))
        for config in [['mixto']*3,['retiro','pago','pago'],['retiro','retiro','pago']]:
            rows=simulate(d,config)
            self.assertEqual(len(rows),len(d))
            for r in rows:
                self.assertTrue(config[r['cashier']-1] in ['mixto',r['action']])
                self.assertGreaterEqual(r['wait'],0)
            for c in range(1,len(config)+1):
                rr=sorted([r for r in rows if r['cashier']==c],key=lambda r:r['start'])
                self.assertTrue(all(a['end']<=b['start'] for a,b in zip(rr,rr[1:])))

    def test_mm1_largo(self):
        rng=np.random.default_rng(91827)
        a=np.cumsum(rng.exponential(2,200000))
        s=rng.exponential(1,200000)
        d=[dict(id=i,arrival=float(t),service=float(s[i]),action='retiro',category=0,route=0) for i,t in enumerate(a)]
        rows=simulate(d,['retiro'],horizon=float(a[-1]+1))
        self.assertAlmostEqual(np.mean([r['wait'] for r in rows[10000:]]),1,delta=.06)

    def test_teoria(self):
        r=theoretical(['retiro','pago','pago'])
        self.assertAlmostEqual(r[0]['rho'],.7*2.34/2.398)
        self.assertTrue(all(x['rho']<1 for x in r))

if __name__=='__main__': unittest.main()
