import unittest
from network import solve,classify,audit
from experiment import profile
from dispatch import rule_dispatch
class NetworkTests(unittest.TestCase):
    def test_zero(self):
        r=solve([0j,0j]);self.assertEqual(r["voltages_pu"],[1.,1.,1.]);self.assertEqual(r["slack_p_kw"],0)
    def test_nominal(self):
        r=solve([10+3j,15+5j]);self.assertEqual(r["status"],"feasible");self.assertGreater(r["slack_p_kw"],25)
    def test_limits(self):
        self.assertEqual(classify([1,.95,1.05],[100,0]),[])
        self.assertEqual(classify([1,.949,1.051],[101,0]),["voltage_bus_1","voltage_bus_2","thermal_line_0"])
        r=solve([20+8j,35+15j]);self.assertIn("voltage_bus_2",r["violations"])
    def test_thermal(self):
        r=solve([10+3j,15+5j],lines=((.12,.08,.005),(.16,.09,.005)))
        self.assertIn("thermal_line_0",r["violations"])
        self.assertIn("thermal_line_1",r["violations"])
    def test_nonconvergence(self):
        self.assertEqual(solve([10+3j,15+5j],max_iter=1)["status"],"nonconverged")
    def test_island(self):
        p=profile((0,24),solar_scale=0)
        r=audit(p,rule_dispatch(p));self.assertEqual(len(r),24)
        self.assertTrue(any("island_reactive_support_unmodeled" in x.get("violations",[]) for x in r))
        self.assertTrue(all(x["grid_limit_kw"]==0 for x in r))
