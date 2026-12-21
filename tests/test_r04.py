import math
import unittest

from phihabitat.r04 import run


class EnergyTests(unittest.TestCase):
    def test_stock_balance_per_tick_and_total(self):
        result = run(seed=31, ticks=42, severity=0.7, profile="lunar")
        s = result["series"]
        a, = result["accounting"]
        stock = a["initial"]
        for i in range(42):
            stock += s["available_generation"][i] - math.fsum(
                s[k][i] for k in ("bio_served", "infra_served", "discretionary_served", "curtailment"))
            self.assertAlmostEqual(stock, s["storage"][i], places=11)
            self.assertLessEqual(s["storage"][i], result["metrics"]["capacity"])
            self.assertGreaterEqual(s["storage"][i], 0)
            if s["discretionary_served"][i] > 0:
                self.assertGreaterEqual(s["storage"][i], s["essential_reserve"][i]-1e-12)
        self.assertAlmostEqual(a["residual"], 0, places=11)
        self.assertAlmostEqual(a["final"], stock, places=11)
        self.assertEqual(result, run(seed=31, ticks=42, severity=0.7, profile="lunar"))

    def test_shared_path_and_truthful_deficit(self):
        single = run(seed=12, ticks=24, fault="single")
        shared = run(seed=12, ticks=24, fault="shared")
        self.assertEqual(single["series"]["path_a_available"][8], 0)
        self.assertEqual(single["series"]["path_b_available"][8], 1)
        self.assertEqual(shared["series"]["path_b_available"][8], 0)
        self.assertGreater(shared["metrics"]["critical_deficit_ticks"], 0)
        self.assertGreater(shared["metrics"]["essential_deficit_total"],
                           single["metrics"]["essential_deficit_total"])
        self.assertAlmostEqual(shared["accounting"][0]["residual"], 0, places=10)
        self.assertTrue(all(d == 0 for d, deficit in
                            zip(shared["series"]["discretionary_served"],shared["series"]["critical_deficit"])
                            if deficit))

    def test_priority_and_vector_override_under_shortage(self):
        r = run(ticks=8, severity=1, bio_demand=[40]*8, infra_demand=30, discretionary_demand=60)
        for b_missing, i_served, d_served in zip(r["series"]["unserved_bio"],
            r["series"]["infra_served"], r["series"]["discretionary_served"]):
            self.assertGreater(b_missing, 0)
            self.assertEqual(i_served, 0)
            self.assertEqual(d_served, 0)

    def test_invalid_inputs_fail_closed(self):
        for kw in ({"severity": math.nan}, {"bio_demand": math.inf}, {"ticks": 129},
                   {"ticks": True}, {"seed": -1}, {"fault": "custom"}, {"profile": ""},
                   {"discretionary_demand": [0]*8}, {"infra_demand": -1}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                run(**kw)
