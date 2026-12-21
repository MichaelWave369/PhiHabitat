from contextlib import contextmanager
import http.client
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from phihabitat.acceptance import BASE,execute
from phihabitat.core import PROFILES,canonical
from phihabitat.habitat import run,verify
from phihabitat.journal import Journal
from phihabitat.contracts import CONTRACTS
from phihabitat.observatory import make_server
from phihabitat.replay import replay

ROOT=Path(__file__).resolve().parents[1]


@contextmanager
def server(db,assets=None):
    with make_server(0,db,assets) as srv:
        t=Thread(target=srv.serve_forever,daemon=True);t.start()
        try: yield srv.server_port
        finally:srv.shutdown();t.join(3)


def request(port,path,value=None,origin=True):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        headers={"Content-Type":"application/json"}
        if origin: headers["Origin"]=f"http://127.0.0.1:{port}"
        c.request("GET" if value is None else "POST",path,body=None if value is None else canonical(value),headers=headers)
        r=c.getresponse()
        return r.status,r.read()
    finally:c.close()


class HabitatAcceptance(unittest.TestCase):
    def test_a_to_j(self):
        a=execute()
        self.assertEqual(a["A"],{"nominal_deficit_ticks":0,"ledgers":10})
        self.assertTrue(a["B"]["oxygen_leak_recorded"] and a["B"]["water_recovery_reduced"])
        self.assertEqual(a["B"]["water_deficit_ticks"],0)  # buffered in this fixture only
        self.assertGreater(a["C"]["food_deficit_ticks"],0)
        self.assertGreater(a["D"]["critical_deficit_ticks"],0)
        self.assertGreater(a["D"]["essential_unserved_total"],0)
        self.assertEqual(a["E"]["single_route_outage_ticks"],0)
        self.assertGreater(a["E"]["shared_bus_outage_ticks"],0)
        self.assertGreater(a["F"]["stock_rows"][0]["loss"],0)
        self.assertTrue(a["G"]["all_allocation_series_equal"])
        self.assertEqual(a["H"]["unrepaired"],["storage"])
        self.assertEqual(a["I"],{"authority_refusals":5,"fabricated_authority_refused":True})
        self.assertTrue(a["J"]["exact_same_runtime_result"])

    def test_profiles_and_bounds(self):
        for profile in PROFILES:
            for seed,ticks,severity in ((0,8,0),(2**32-1,128,1)):
                with self.subTest(profile=profile,seed=seed):
                    result=run({**BASE,"profile":profile,"seed":seed,"ticks":ticks,"severity":severity,"fault":"maintenance"})
                    self.assertTrue(verify(result))
                    self.assertEqual(len(result["stations"]),9)
                    self.assertTrue(all(len(v)==ticks for s in result["stations"] for v in s["series"].values()))

    def test_couplings_are_observed_not_promised(self):
        a=run(BASE)
        b=run({**BASE,"fault":"blackout"})
        self.assertNotEqual(a["stations"][0]["series"]["oxygen"],b["stations"][0]["series"]["oxygen"])
        self.assertNotEqual(a["stations"][2]["series"]["production"],b["stations"][2]["series"]["production"])
        self.assertNotEqual(a["stations"][7]["series"]["biological_served"],b["stations"][7]["series"]["biological_served"])
        self.assertEqual(len(CONTRACTS),16)
        self.assertTrue(all(not e["transactions"] and not e["dispatch"] and e["authority"]=="none" for e in CONTRACTS))

    def test_journal_replay_and_tamper(self):
        with TemporaryDirectory() as directory:
            db=Path(directory)/"run.sqlite"
            artifact=Path(directory)/"run.json"
            sample=run(BASE);artifact.write_bytes(canonical(sample))
            before=artifact.read_bytes()
            self.assertTrue(replay(artifact)["exact_result_match"])
            self.assertEqual(artifact.read_bytes(),before)
            with Journal(db) as journal: journal.put(sample);journal.put(sample)
            with Journal(db) as journal: self.assertEqual(len(journal.history()),1)
            forged={**sample,"guardian":{**sample["guardian"],"real_control_allowed":True}}
            artifact.write_bytes(canonical(forged))
            with self.assertRaises(ValueError): replay(artifact)

    def test_actual_server_loopback_and_no_partial_result(self):
        with TemporaryDirectory() as directory:
            db=Path(directory)/"run.sqlite"
            with server(db) as port:
                self.assertEqual(request(port,"/api/run",BASE,False)[0],403)
                self.assertEqual(request(port,"/api/run",{**BASE,"crew":4})[0],422)
                status,artifact=request(port,"/api/run",BASE)
                self.assertEqual(status,200)
                self.assertEqual(artifact,canonical(run(BASE)))
                self.assertEqual(len(json.loads(request(port,"/api/history")[1])["history"]),1)
                self.assertEqual(request(port,"/../LICENSE")[0],404)

    @unittest.skipUnless((ROOT/"studio/dist/index.html").is_file(),"Build the Studio before verifying assets")
    def test_built_assets_served(self):
        with TemporaryDirectory() as directory:
            with server(Path(directory)/"temp.sqlite",ROOT/"studio/dist") as port:
                import re
                status,page=request(port,"/")
                self.assertEqual(status,200)
                js=re.search(rb'src="(/assets/[^"]+\.js)"',page)
                self.assertIsNotNone(js)
                self.assertEqual(request(port,js[1].decode())[0],200)

    def test_zero_severity_is_not_a_hidden_fault(self):
        calm=run({**BASE,"severity":0})
        for fault in ("blackout","shared","resource","crop","maintenance","single"):
            with self.subTest(fault=fault):
                requested=run({**BASE,"severity":0,"fault":fault})
                self.assertEqual(requested["stations"],calm["stations"])
                self.assertEqual(requested["guardian"]["effective_fault"],"none")
