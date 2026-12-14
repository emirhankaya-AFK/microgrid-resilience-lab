import unittest,copy,itertools
from microgrid import Battery,optimize,verify
from experiment import profile,run

def p(c,f,s,g,tariff=None):return dict(critical=c,flexible=f,solar=s,grid_limit=g,tariff=tariff or [1]*len(c))
class DispatchTests(unittest.TestCase):
    def test_grid_only(self):
        r=optimize(p([2],[3],[0],[10]),Battery(1,0,0,0));self.assertAlmostEqual(r['operating_cost'],5,places=5)
    def test_priority(self):
        r=optimize(p([5],[5],[0],[3]),Battery(1,0,0,0));self.assertAlmostEqual(r['critical_unserved_kwh'],2,places=5);self.assertAlmostEqual(r['flexible_unserved_kwh'],5,places=5)
    def test_reserve(self):
        r=optimize(p([10],[0],[0],[0]),Battery(10,4,8,10,1,1));self.assertAlmostEqual(r['critical_unserved_kwh'],6,places=5);self.assertAlmostEqual(r['dispatch']['soc'][0],4,places=5)
    def test_efficiency(self):
        r=optimize(p([0,10],[0,0],[10,0],[0,0]),Battery(20,0,0,10,.8,.8));self.assertAlmostEqual(r['critical_unserved_kwh'],3.6,places=5)
    def test_half_hour(self):
        r=optimize(p([4],[0],[0],[0]),Battery(10,0,2,10,1,1),dt=.5);self.assertAlmostEqual(r['critical_unserved_kwh'],0,places=5);self.assertAlmostEqual(r['dispatch']['soc'][0],0,places=5)
    def test_terminal(self):
        r=optimize(p([0],[0],[0],[10]),Battery(10,0,0,10,1,1),terminal=5);self.assertGreaterEqual(r['dispatch']['soc'][-1],5-1e-6)
    def test_invalid(self):
        for bad in (p([-1],[0],[0],[0]),p([float('nan')],[0],[0],[0]),p([1,2],[0],[0],[0])):
            with self.assertRaises(ValueError):optimize(bad)
    def test_tamper(self):
        a=profile((17,23));b=Battery();r=optimize(a,b);r['dispatch']['soc'][0]+=1
        with self.assertRaises(AssertionError):verify(a,b,r)
    def test_exhaustive_oracle(self):
        # Integer microcase: independent enumeration of all feasible battery/grid decisions.
        a=p([1,2],[0,0],[0,0],[2,2],[1,3]);b=Battery(2,0,0,2,1,1,0)
        vals=[]
        for x,y in itertools.product(range(-2,3),repeat=2):
            if 0<=x<=2 and 0<=x+y<=2 and 0<=1+x<=2 and 0<=2+y<=2:vals.append(1+x+3*(2+y))
        r=optimize(a,b);self.assertAlmostEqual(r['operating_cost'],min(vals),places=5)
    def test_curtail(self):
        r=optimize(p([0],[0],[5],[0]),Battery(1,0,1,0));self.assertAlmostEqual(r['dispatch']['curtail'][0],5,places=5)
    def test_outages(self):
        for c in run()['cases']:
            a=c['reports'];self.assertLessEqual(a['battery']['critical_unserved_kwh'],a['no_battery']['critical_unserved_kwh']+1e-5)
            for i,lim in enumerate(c['profile']['grid_limit']):
                if not lim:self.assertAlmostEqual(a['battery']['dispatch']['grid'][i],0,places=6)
if __name__=='__main__':unittest.main()
