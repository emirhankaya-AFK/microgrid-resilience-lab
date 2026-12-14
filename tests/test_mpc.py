import unittest,copy
from experiment import profile
from microgrid import Battery
from dispatch import check
from mpc import mpc_dispatch,forecast,train_seasonal,measured_profile,forecast_mae
class MPCTests(unittest.TestCase):
    def test_no_future_actual(self):
        p=profile((17,23));b=Battery()
        base=mpc_dispatch(p,b)
        for t in range(1,13):
            z=copy.deepcopy(p)
            for k in ("critical","flexible","solar","grid_limit"):z[k][t:]=[0.]*(24-t)
            r=mpc_dispatch(z,b)
            for k in base["dispatch"]:self.assertEqual(base["dispatch"][k][:t],r["dispatch"][k][:t])
    def test_unannounced_outage(self):
        a=profile();b=profile((8,20))
        x,y=mpc_dispatch(a),mpc_dispatch(b)
        self.assertEqual(x["steps"][:8][0]["forecast"],y["steps"][:8][0]["forecast"])
        for k in x["dispatch"]:self.assertEqual(x["dispatch"][k][:8],y["dispatch"][k][:8])
        self.assertTrue(all(v==0. for v in y["dispatch"]["grid"][8:20]))
    def test_announced_schedule(self):
        p=profile((3,8));obs={k:v[0] for k,v in p.items()}
        a=forecast(obs,0,24,None,p["tariff"]);b=forecast(obs,0,24,None,p["tariff"],p["grid_limit"])
        self.assertEqual(a["grid_limit"],[25.]*6);self.assertEqual(b["grid_limit"],[25.,25.,25.,0.,0.,0.])
    def test_state_and_bounds(self):
        p=profile((0,24),solar_scale=0.);b=Battery()
        r=mpc_dispatch(p,b);check(p,b,r)
        self.assertEqual(len(r["steps"]),24)
        self.assertGreater(r["critical_unserved_kwh"],0.)
    def test_forecast_train_and_metrics(self):
        d=[{"hours":[{"load_kw":float(i),"solar_kw":2.} for i in range(24)]}]
        s=train_seasonal(d);self.assertEqual(s["load"][3],3.)
        m=forecast_mae(d,s);self.assertEqual(m["load"]["persistence_mae_kw"],1.);self.assertEqual(m["load"]["seasonal_mae_kw"],0.)
        p=measured_profile(d[0]);self.assertTrue(all(abs(x+y-i)<1e-12 for i,(x,y) in enumerate(zip(p["critical"],p["flexible"]))))
