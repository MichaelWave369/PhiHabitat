import math
import unittest

from phihabitat.r02 import run


class Research2Tests(unittest.TestCase):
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
        self.assertTrue(bad["metrics"]["leak_detected"])
        self.assertGreater(bad["metrics"]["reserve_draw"],0)
        self.assertGreater(bad["metrics"]["unserved"],0)
        fraction=bad["series"]["recovery_fraction"]
        self.assertEqual(fraction[30],0)
        self.assertGreater(fraction[-1],fraction[30])
        self.assertFalse(bad["metrics"]["potability_claimed"])

    def test_guardrails(self):
        for kw in (dict(seed=True),dict(seed=2**32),dict(ticks=7),dict(ticks=129),
                   dict(severity=float("inf")),dict(severity=True),dict(profile="unsupported"),
                   dict(support=[1.])):
            with self.assertRaises(ValueError):
                run(**kw)
