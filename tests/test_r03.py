import math
import unittest

from phihabitat.r03 import run


class Research3Tests(unittest.TestCase):
    def test_accounting_and_replay(self):
        for profile in ("terrestrial","remote","underwater","orbital","lunar","interplanetary"):
            for severity in (0,1):
                r=run(seed=29,ticks=32,severity=severity,profile=profile)
                self.assertEqual(r,run(seed=29,ticks=32,severity=severity,profile=profile))
                self.assertTrue(all(len(v)==32 and all(math.isfinite(x) and x>=0 for x in v)
                                    for v in r["series"].values()))
                for l in r["accounting"]:
                    reconstructed=math.fsum((l["initial"],l["input"],-l["output"],-l["loss"]))
                    self.assertAlmostEqual(reconstructed,l["final"],places=9)
                    self.assertAlmostEqual(l["residual"],0,places=9)

    def test_truthful_failure(self):
        nom=run(seed=0,ticks=64)
        bad=run(seed=0,ticks=64,severity=1)
        self.assertTrue(nom["metrics"]["initial_delay_verified"])
        self.assertLess(bad["metrics"]["production_total"],nom["metrics"]["production_total"])
        self.assertGreater(bad["metrics"]["unserved"], nom["metrics"]["unserved"])
        self.assertEqual(run(ticks=64,water_support=0)["metrics"]["production_total"],0)
        self.assertEqual(run(ticks=64,energy_support=0)["metrics"]["production_total"],0)

    def test_guardrails(self):
        for kw in (dict(seed=True),dict(seed=2**32),dict(ticks=7),dict(ticks=129),
                   dict(severity=float("inf")),dict(severity=True),dict(profile="unsupported"),
                   dict(water_support=[1.])):
            with self.assertRaises(ValueError):
                run(**kw)
