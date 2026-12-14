import unittest,copy
from unittest.mock import patch
from types import SimpleNamespace
from microgrid import Battery,optimize
from dispatch import check,rule_dispatch,attempt
from experiment import profile
from oracle import run
from test_microgrid import p

class DispatchV2(unittest.TestCase):
    def test_oracle(self):self.assertEqual(len(run()),24)
    def test_timestep(self):
        for dt in (.25,.5,1):
            a=p([4],[0],[0],[0]);b=Battery(10,0,4,10,1,1)
            r=optimize(a,b,dt=dt);check(a,b,r)
            self.assertAlmostEqual(r["dispatch"]["soc"][0],4-4*dt,places=5)
    def test_loss_and_terminal(self):
        for efficiency in (.7,.8,.9):
            a=p([0,10],[0,0],[10,0],[0,0]);b=Battery(20,0,0,10,efficiency,efficiency)
            r=optimize(a,b);check(a,b,r)
            self.assertAlmostEqual(r["critical_unserved_kwh"],10-10*efficiency**2,places=5)
            a=p([0],[0],[0],[10]);b=Battery(10,0,0,10,efficiency,efficiency)
            r=optimize(a,b,terminal=5);check(a,b,r,5)
            self.assertAlmostEqual(r["dispatch"]["charge"][0],5/efficiency,places=5)
    def test_infeasible_terminal(self):
        r=attempt("infeasible","perfect_foresight_milp",p([0],[0],[0],[0]),Battery(10,0,0,10),terminal=5)
        self.assertEqual(r["status"],"infeasible");self.assertIsNone(r["report"]);self.assertTrue(r["reason"])
    def test_limit_not_optimal(self):
        with patch("microgrid.milp",return_value=SimpleNamespace(status=1,message="Time limit reached")):
            r=attempt("limit","perfect_foresight_milp",p([0],[0],[0],[0]),Battery())
        self.assertEqual(r["status"],"solver_limit");self.assertIsNone(r["report"])
    def test_no_future_rule(self):
        for t in range(1,13):
            a=profile((17,23));z=copy.deepcopy(a)
            for k in z:z[k][t:]=[0.]*(24-t)
            x,y=rule_dispatch(a),rule_dispatch(z)
            for k in x["dispatch"]:self.assertEqual(x["dispatch"][k][:t],y["dispatch"][k][:t])
    def test_rule_priority(self):
        a=p([5],[5],[0],[3]);b=Battery(1,0,0,0)
        r=rule_dispatch(a,b);self.assertEqual(r["critical_unserved_kwh"],2);self.assertEqual(r["flexible_unserved_kwh"],5)
    def test_metrics(self):
        a=p([0,2],[0,0],[4,0],[0,0]);b=Battery(3,0,0,3,1,1,1)
        m=check(a,b,rule_dispatch(a,b));self.assertEqual(m["pv_used_kwh"],3);self.assertEqual(m["curtailed_kwh"],1);self.assertEqual(m["throughput_kwh"],5);self.assertEqual(m["grid_kwh"],0);self.assertEqual(m["terminal_soc_kwh"],1)
        self.assertAlmostEqual(m["equivalent_full_cycles"],5/6)
    def test_invalid(self):
        for bad in ([-1],[float("inf")],[float("nan")],[1,2]):
            with self.assertRaises(ValueError):rule_dispatch(p(bad,[0],[0],[0]))
        with self.assertRaises(ValueError):rule_dispatch(p([0],[0],[0],[0]),Battery(initial=100))
    def test_independent_tamper(self):
        a=profile((17,23));r=rule_dispatch(a)
        for k in ("soc","grid","charge","curtail","shed_critical"):
            bad=copy.deepcopy(r);bad["dispatch"][k][17]+=.01
            with self.assertRaises(AssertionError):check(a,Battery(),bad)
