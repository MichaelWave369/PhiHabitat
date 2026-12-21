import unittest
from phihabitat.core import Refused
from phihabitat.r09 import simulate,service_health

class MaintenanceTests(unittest.TestCase):
    def test_independent_and_shared_fault_diverge(self):
        single=simulate(severity=1,fault="single",repair_budget=0)
        shared=simulate(severity=1,fault="shared",repair_budget=0)
        self.assertEqual(single["metrics"]["essential_outage_ticks"],0)
        self.assertGreater(shared["metrics"]["essential_outage_ticks"],0)
        self.assertGreater(shared["metrics"]["cascade_component_ticks"],0)

    def test_repair_no_fictional_resources(self):
        d=simulate(severity=1,fault="maintenance",repair_budget=4)
        self.assertEqual(d["metrics"]["unrepaired"],["storage"])
        self.assertEqual(d["series"]["repair_budget"][-1],0)
        self.assertEqual(d["accounting"][0]["residual"],0)
        self.assertTrue(all(x["tick"]%4==0 for x in d["metrics"]["events"] if x["event"]=="simulated_repair"))

    def test_cycle_or_missing_dependency_fails_closed(self):
        for g in ({"a":(("b",),)}, {"a":(("b",),),"b":(("a",),)}):
            with self.assertRaises(Refused): service_health(set(),g)
