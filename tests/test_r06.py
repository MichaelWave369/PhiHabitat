import json
import math
import unittest

from phihabitat.r06 import run


class StructureTests(unittest.TestCase):
    def test_nominal_damping_and_independent_balance(self):
        result = run()
        es = result["series"]["mechanical_energy"]
        self.assertTrue(all(left >= right >= 0 for left, right in zip(es, es[1:])))
        for row in result["accounting"]:
            self.assertAlmostEqual(row["final"], row["initial"] + row["input"] -
                                   row["output"] - row["loss"], places=6)
        self.assertTrue(result["metrics"]["energy_accounting_within_tolerance"])

    def test_impulse_modes_and_limit(self):
        result = run(seed=4294967295, severity=1, ticks=128, profile="interplanetary")
        impulse = result["series"]["impulse_work"]
        self.assertEqual(sum(item != 0 for item in impulse), 1)
        self.assertGreater(impulse[128 // 3], 0)
        self.assertGreater(result["metrics"]["natural_angular_frequencies"][1],
                           result["metrics"]["natural_angular_frequencies"][0])
        self.assertTrue(all(len(vals) == 128 and all(map(math.isfinite, vals))
                            for vals in result["series"].values()))
        self.assertTrue(result["metrics"]["energy_accounting_within_tolerance"])

    def test_analytic_convergence_rotation_separation_and_replay(self):
        result = run(811, 18, 0.4, "orbital")
        self.assertEqual(result, run(811, 18, 0.4, "orbital"))
        self.assertEqual(result["metrics"]["model_version"], "phihabitat.r06.v1")
        for order in result["metrics"]["convergence"]["observed_orders"]:
            self.assertGreater(order, 3.6)
            self.assertLess(order, 4.4)
        a, b, c = [x["normalized_acceleration"]
                   for x in result["metrics"]["rotation_identity_examples"]]
        self.assertAlmostEqual(b, 4 * a)
        self.assertAlmostEqual(c, 2 * a)
        json.dumps(result, allow_nan=False)

    def test_invalid_configuration(self):
        for args in (dict(seed=True), dict(seed=2**32), dict(ticks=7), dict(ticks=129),
                     dict(severity=float("nan")), dict(severity=True), dict(severity=-0.1),
                     dict(profile=[]), dict(profile="unknown")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                run(**args)
