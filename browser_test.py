import json,os,threading,unittest,struct,base64
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parent
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch()
    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.p.stop();cls.server.shutdown();cls.server.server_close()
    def setUp(self):
        self.context=self.browser.new_context(accept_downloads=True,viewport={"width":1100,"height":900});self.page=self.context.new_page()
        self.errors=[];self.failed=[];self.requests=[]
        self.page.on("pageerror",lambda e:self.errors.append(str(e)))
        self.page.on("requestfailed",lambda e:self.failed.append(e.url))
        self.page.on("request",lambda e:self.requests.append(e.url))
        self.url=os.environ.get("MICROGRID_TEST_URL",f"http://127.0.0.1:{self.server.server_port}/")
        self.assertEqual(self.page.goto(self.url).status,200)
        expect(self.page.locator("#status")).to_contain_text("rule_feasible")
    def tearDown(self):
        self.assertEqual(self.errors,[]);self.assertEqual(self.failed,[])
        self.assertTrue(all(x.startswith(self.url) or x.startswith("blob:") for x in self.requests),self.requests)
        self.context.close()
    def export(self):
        with self.page.expect_download() as d:self.page.locator("#export").click()
        return json.loads(d.value.path().read_text())
    def load(self,obj):
        self.page.locator("#import").set_input_files({"name":"scenario.json","mimeType":"application/json","buffer":json.dumps(obj).encode()})
    def test_scenario_and_policy(self):
        expect(self.page.locator("#scenario option")).to_have_count(9)
        self.page.locator("#scenario").select_option("1")
        for p in ("causal_rule","causal_mpc","perfect_foresight_milp"):
            self.page.locator("#policy").select_option(p);expect(self.page.locator("#comparison tr")).to_have_count(3)
            a=json.loads((ROOT/"dashboard.json").read_text())["scenarios"][1]["reports"][p]
            expect(self.page.locator("#metrics strong").first).to_have_text(f'{a["report"]["critical_unserved_kwh"]:.3f}')
            self.assertEqual(json.loads(self.page.locator('[data-series="SOC"]').get_attribute("data-values")),a["report"]["dispatch"]["soc"])
            expect(self.page.locator("#intervals tr")).to_have_count(24)
        expect(self.page.locator("#network")).to_contain_text("separate modeled AC checks")
    def test_raw_intervals_and_comparison(self):
        source=json.loads((ROOT/"dashboard.json").read_text())["scenarios"][1]
        self.page.locator("#scenario").select_option("1")
        p=source["profile"]
        rows=self.page.locator("#comparison tr").all()
        self.assertEqual(len(rows),3)
        for row,(policy,a) in zip(rows,source["reports"].items()):
            t=row.locator("td").all_text_contents()
            self.assertEqual(t[1],a["status"])
            for got,v in zip(t[2:6],[a["metrics"]["critical_unserved_kwh"],a["metrics"]["flexible_unserved_kwh"],a["report"]["operating_cost"],a["metrics"]["terminal_soc_kwh"]]):
                self.assertAlmostEqual(float(got),v,delta=.000501)
            self.page.locator("#policy").select_option(policy)
            d=a["report"]["dispatch"];dt=a["report"]["dt_hours"]
            raw=self.page.locator("#intervals tr").all()
            self.assertEqual(len(raw),len(d["soc"]))
            for i,tr in enumerate(raw):
                values=[i*dt,p["critical"][i]+p["flexible"][i],p["solar"][i],p["grid_limit"][i],d["grid"][i],d["charge"][i],d["discharge"][i],d["soc"][i],d["shed_critical"][i],d["shed_flexible"][i]]
                cells=tr.locator("td").all_text_contents()
                for got,v in zip(cells[:10],values):self.assertAlmostEqual(float(got),v,delta=.000501)
                self.assertEqual(cells[10],a["network"][i]["status"])
    def test_python_rule_parity(self):
        fixtures=json.loads((ROOT/"browser-fixtures.json").read_text())
        self.assertEqual(len(fixtures),12)
        actual=self.page.evaluate("""async cases=>{const m=await import('./browser_model.mjs');return cases.map(c=>m.localRule(c));}""",[x["case"] for x in fixtures])
        def close(a,b,path=""):
            if isinstance(b,(int,float)) and not isinstance(b,bool):self.assertAlmostEqual(a,b,delta=1e-6,msg=path)
            elif isinstance(b,list):
                self.assertEqual(len(a),len(b))
                for i,(u,v) in enumerate(zip(a,b)):close(u,v,path+str(i))
            elif isinstance(b,dict):
                self.assertEqual(set(a),set(b))
                for k in b:close(a[k],b[k],path+"."+k)
            else:self.assertEqual(a,b,path)
        for a,f in zip(actual,fixtures):
            close(a["report"],f["expected"]["report"]);close(a["metrics"],f["expected"]["metrics"])
    def test_custom(self):
        c={"id":"analytic","profile":{"critical":[3,3],"flexible":[2,2],"solar":[0,0],"tariff":[1,1],"grid_limit":[10,0]},"battery":{"capacity":4,"reserve":1,"initial":3,"max_kw":2,"eta_charge":1,"eta_discharge":1,"wear_cost":0}}
        self.page.locator("#custom").fill(json.dumps(c));self.page.locator("#run").click()
        expect(self.page.locator("#editor-status")).to_have_text("Computed locally: causal rule")
        r=self.export()["scenarios"][-1]["reports"]["causal_rule"]["report"]
        self.assertEqual(r["critical_unserved_kwh"],1);self.assertEqual(r["flexible_unserved_kwh"],2)
        self.assertEqual(r["dispatch"]["grid"],[5,0]);self.assertEqual(r["dispatch"]["soc"],[3,1])
        expect(self.page.locator("#network")).to_contain_text("Not checked")
    def test_roundtrip(self):
        x=self.export();x["metadata"]["nested"]={"array":[1,"a",{"flag":True}]};x["selected_scenario"]=8;x["selected_policy"]="causal_mpc"
        self.load(x);expect(self.page.locator("#import-status")).to_have_text("Imported 9 scenarios");self.assertEqual(self.export(),x)
        self.page.locator("#copy").click();self.page.locator("#run").click()
        expect(self.page.locator("#editor-status")).to_have_text("Computed locally: causal rule")
        y=self.export();self.load(y);expect(self.page.locator("#import-status")).to_have_text("Imported 10 scenarios");self.assertEqual(self.export(),y)
    def test_invalid(self):
        before=self.export();self.page.locator("#custom").fill('{"profile":{}}');self.page.locator("#run").click();expect(self.page.locator("#editor-status")).to_contain_text("Rejected")
        self.load({"schema_version":2,"scenarios":[]});expect(self.page.locator("#import-status")).to_contain_text("Rejected");self.assertEqual(self.export(),before)
        self.page.locator("#import").set_input_files({"name":"big.json","mimeType":"application/json","buffer":b" "*5000001});expect(self.page.locator("#import-status")).to_contain_text("Maximum file size");self.assertEqual(self.export(),before)
    def test_plot_data(self):
        c=json.loads((ROOT/"dashboard.json").read_text())["scenarios"][1];self.page.locator("#scenario").select_option("1")
        self.assertEqual(json.loads(self.page.locator('[data-series="PV"]').get_attribute("data-values")),c["profile"]["solar"])
        self.assertEqual(json.loads(self.page.locator('[data-series="Load"]').get_attribute("data-values")),[a+b for a,b in zip(c["profile"]["critical"],c["profile"]["flexible"])])
        self.assertEqual(self.page.locator("#power [data-outage]").count(),sum(v==0 for v in c["profile"]["grid_limit"]))
    def test_mobile_keyboard(self):
        self.page.set_viewport_size({"width":375,"height":812})
        def tab_to(id):
            for _ in range(50):
                if self.page.evaluate("document.activeElement.id")==id:return
                self.page.keyboard.press("Tab")
            self.fail("Not keyboard accessible: "+id)
        tab_to("scenario");self.page.keyboard.press("ArrowDown");self.page.keyboard.press("Enter")
        tab_to("copy");self.page.keyboard.press("Enter");tab_to("run");self.page.keyboard.press("Enter")
        expect(self.page.locator("#editor-status")).to_have_text("Computed locally: causal rule")
        tab_to("export")
        with self.page.expect_download() as d:self.page.keyboard.press("Enter")
        self.assertEqual(json.loads(d.value.path().read_text())["schema_version"],2)
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"),375)
    def test_screenshot(self):
        self.page.locator("#scenario").select_option("1");self.page.locator("#policy").select_option("causal_mpc")
        image=self.page.screenshot(path=str(ROOT/"microgrid-interface.png"),full_page=True)
        w,h=struct.unpack(">II",image[16:24]);b=base64.b64encode(image).decode()
        labels=[("scenario","1. Scenario and controller"),("power","2. Load, PV and unserved power"),("soc","3. Battery state"),("comparison","4. Matched policy outcomes"),("network","5. AC diagnostic"),("custom","6. Local scenario editor")]
        texts=[]
        for id,label in labels:
            y=self.page.locator("#"+id).evaluate("(e)=>e.getBoundingClientRect().y+window.scrollY+12")
            texts.append(f'<path d="M {w+4} {y} H {w-25}" stroke="#a54b17" stroke-width="2"/><text x="{w+8}" y="{y}" font-size="15" font-family="sans-serif">{label}</text>')
        (ROOT/"microgrid-annotated.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w+300}" height="{h}"><rect width="100%" height="100%" fill="white"/><image href="data:image/png;base64,{b}" width="{w}" height="{h}"/>{"".join(texts)}</svg>')
if __name__=="__main__":unittest.main(verbosity=2)
