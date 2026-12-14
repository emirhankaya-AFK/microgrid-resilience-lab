import unittest
from collections import Counter
from resilience import stress,error_cases,sizing,durations,evaluate
from microgrid import Battery
from experiment import profile
from resilience import case
class ResilienceTests(unittest.TestCase):
    def test_fixed_categories(self):
        self.assertEqual(Counter(x["category"] for x in stress()),dict.fromkeys(("long_outage","consecutive_outage","low_pv","load_surge","low_soc","forecast_error"),4))
    def test_error_grid(self):
        r=list(error_cases());self.assertEqual(len(r),36)
        for i in range(0,36,3):
            a=r[i:i+3];self.assertEqual([x["forecast_error"] for x in a],[0.,.1,.3]);self.assertTrue(all(x["profile"]==a[0]["profile"] for x in a))
    def test_sizes(self):
        self.assertEqual(len({(x["battery"]["capacity"],x["battery"]["initial"]/x["battery"]["capacity"]) for x in sizing()}),12)
    def test_failure_retention(self):
        r=evaluate(list(durations())[-1],"perfect_foresight_milp")
        self.assertEqual(r["status"],"infeasible");self.assertTrue(r["reason"]);self.assertIsNone(r["report"]);self.assertEqual(r["failure_stage"],"dispatch")
    def test_rule_counterexample_and_ac(self):
        c=case("counterexample","fixture",profile((0,24),solar_scale=0))
        a=evaluate(c,"causal_rule");b=evaluate(c,"perfect_foresight_milp")
        self.assertLess(b["metrics"]["critical_unserved_kwh"],a["metrics"]["critical_unserved_kwh"]-5e-6)
        for r in (a,b):
            self.assertEqual(len(r["network"]),24);self.assertGreater(r["network_counts"].get("violation",0),0)
