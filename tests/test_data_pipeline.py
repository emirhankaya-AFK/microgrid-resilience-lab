import unittest,csv,io
from data_pipeline import windows,split,cumulative_interval
PREFIX="DE_KN_residential3"
class DataTests(unittest.TestCase):
    def fixture(self,marked=False,negative=False):
        o=io.StringIO();w=csv.writer(o);w.writerow(["utc_timestamp","interpolated",*[PREFIX+"_"+x for x in ("grid_import","grid_export","pv")]])
        w.writerow(["2015-12-31T23:00:00Z","",100,100,100])
        for i in range(24):w.writerow([f"2016-01-01T{i:02}:00:00Z","residential_003_pv;" if marked and i==2 else "",100+i+1,100+(i+1)*.5+(5 if negative and i==3 else 0),100+2*(i+1)])
        return o.getvalue().encode()
    def test_load_reconstruction(self):
        d,e=windows(self.fixture(),PREFIX);self.assertEqual(len(d),1);self.assertEqual(d[0]["hours"][0]["load_kw"],2.5);self.assertEqual(e["missing_previous_endpoint"],1)
    def test_no_imputation(self):
        d,e=windows(self.fixture(marked=True),PREFIX);self.assertEqual(d,[]);self.assertEqual(e["provider_interpolated"],1)
        d,e=windows(self.fixture(negative=True),PREFIX);self.assertEqual(d,[]);self.assertEqual(e["reset_or_negative_load"],1)
    def test_meter_reset(self):
        self.assertEqual(cumulative_interval(3,5),2)
        with self.assertRaises(ValueError):cumulative_interval(5,3)
    def test_disjoint(self):
        import datetime
        d=[{"date":str(datetime.date(2016,1,1)+datetime.timedelta(days=i))} for i in range(100)]
        p=split(d);self.assertEqual([len(x) for x in p.values()],[50,20,30]);self.assertEqual(len({x["date"] for v in p.values() for x in v}),100)
    def test_insufficient(self):
        with self.assertRaises(ValueError):split([])
