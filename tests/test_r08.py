import itertools
import math
import unittest

from phihabitat.r08 import PROFILES, allocate, network_available, run


class PopulationInfrastructureTests(unittest.TestCase):
    def test_priority_and_proportional_essential_allocation(self):
        self.assertEqual(allocate(3, (2, 4), 1, 2)["biological_assigned"], [1, 2])
        for order in itertools.permutations((1, 2, 5)):
            result = allocate(4, order, 3, 4)
            self.assertEqual(result["biological_assigned"], [x*.5 for x in order])
            self.assertEqual(result["biological_shortfall"], 4)
            self.assertEqual(result["infrastructure_assigned"], 0)
            self.assertEqual(result["discretionary_assigned"], 0)
            self.assertTrue(result["critical_deficit"])
        partial = allocate(8, (2,4), 5, 9)
        self.assertEqual(partial["infrastructure_assigned"], 2)
        self.assertEqual(partial["discretionary_assigned"], 0)
        self.assertEqual(allocate(18, (2,4), 5, 9)["discretionary_assigned"], 7)

    def test_anc_changes_only_separate_preview(self):
        poor = run(seed=18,ticks=32,severity=0.8,anc_balance=0)
        wealthy = run(seed=18,ticks=32,severity=0.8,anc_balance=1000000)
        self.assertEqual(poor["series"], wealthy["series"])
        self.assertEqual(poor["accounting"], wealthy["accounting"])
        self.assertNotEqual(poor["metrics"]["optional_economy"], wealthy["metrics"]["optional_economy"])

    def test_scarcity_and_redundancy_are_truthfully_distinct(self):
        halted = run(capacity=0, severity=.8)
        self.assertEqual(halted["metrics"]["essential_allocation_status"],"UNRESOLVED_CRITICAL_DEFICIT")
        self.assertEqual(halted["metrics"]["critical_deficit_ticks"],24)
        self.assertFalse(any(halted["series"]["compute_delivered"]))
        self.assertTrue(network_available(False,True,True))
        self.assertFalse(network_available(False,True,False))
        single = run(severity=.4)
        common = run(severity=.8)
        self.assertEqual(single["metrics"]["network_outage_ticks"],0)
        self.assertGreater(common["metrics"]["network_outage_ticks"],0)
        self.assertTrue(any(a and not b for a,b in zip(common["series"]["path_b_available"],
                                                     common["series"]["network_available"])))

    def test_replay_accounting_and_all_profiles(self):
        for profile in PROFILES:
            for ticks in (8,24,128):
                with self.subTest(profile=profile,ticks=ticks):
                    result = run(seed=17,ticks=ticks,profile=profile,severity=.55)
                    self.assertEqual(result,run(seed=17,ticks=ticks,profile=profile,severity=.55))
                    self.assertTrue(all(len(samples)==ticks and all(math.isfinite(x) for x in samples)
                                        for samples in result["series"].values()))
                    ledger=result["accounting"][0]
                    self.assertAlmostEqual(ledger["initial"]+ledger["input"]-ledger["output"]-
                                           ledger["loss"],ledger["final"],places=8)
                    self.assertLess(abs(ledger["residual"]),1e-8)
        self.assertEqual(run(ticks=8,capacity=[1,2,3,4,5,6,7,8])["series"]["available_capacity"],
                         [1,2,3,4,5,6,7,8])

    def test_invalid_inputs_refuse(self):
        for options in ({"ticks":True},{"ticks":129},{"seed":-1},{"severity":math.inf},
                        {"profile":"unknown"},{"capacity":[0]}, {"capacity":True},
                        {"capacity":math.nan},{"anc_balance":-1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                run(**options)
        with self.assertRaises(ValueError): allocate(2,[1,math.nan])
        with self.assertRaises(ValueError): network_available(1,True,True)
