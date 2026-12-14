import unittest
from heldout_study import paired,penalty
from reproduce import compare
class StudyTests(unittest.TestCase):
    def test_bootstrap(self):
        a=paired([.2]*40,61704);self.assertEqual(a["pairs"],40);self.assertAlmostEqual(a["mean"],.2);self.assertEqual(a["ci95"],[.2,.2])
    def test_failure_penalty(self):
        c={"profile":{"critical":[1,2,3]}};self.assertEqual(penalty(c,{"metrics":None}),6)
        self.assertEqual(penalty(c,{"metrics":{"critical_unserved_kwh":.4}}),.4)
    def test_repeat_not_hide_status(self):
        self.assertTrue(compare({"status":"timeout","elapsed_ms":1},{"status":"timeout","elapsed_ms":2}))
        self.assertFalse(compare({"status":"timeout","elapsed_ms":1},{"status":"optimal","elapsed_ms":2}))
        self.assertFalse(compare({"metrics":{"critical_unserved_kwh":1}},{"metrics":{"critical_unserved_kwh":2}}))
