import json
import unittest
from phihabitat.r07 import has_cycle, run


class CircularTests(unittest.TestCase):
    def test_independent_accounting_and_nonnegative(self):
        for profile in ("terrestrial", "remote", "underwater", "orbital", "lunar", "interplanetary"):
            with self.subTest(profile=profile):
                r = run(seed=9, ticks=128, severity=0.85, profile=profile)
                data = r["series"]
                for key, seq in data.items():
                    self.assertEqual(len(seq), 128)
                    if key != "residual":
                        self.assertGreaterEqual(min(seq), 0)
                self.assertTrue(all(p >= x for p, x in zip(data["processed"], data["recovered"])))
                b = r["accounting"][0]
                self.assertAlmostEqual(b["final"], b["initial"] + b["input"] -
                                       b["output"] - b["loss"], places=10)
                self.assertTrue(r["metrics"]["mass_accounting_within_tolerance"])
                json.dumps(r, allow_nan=False)

    def test_outage_reduces_recovery_and_shortfall_visible(self):
        demand = [3.0] * 24
        normal = run(retired_demand=demand)
        outage = run(severity=1, retired_demand=demand)
        self.assertLess(sum(outage["series"]["recovered"]), sum(normal["series"]["recovered"]))
        self.assertGreater(outage["metrics"]["unmet_material_demand"],
                           normal["metrics"]["unmet_material_demand"])
        self.assertGreater(outage["metrics"]["external_makeup_shortfall"], 0)
        self.assertTrue(outage["metrics"]["contains_directed_cycle"])
        self.assertFalse(outage["metrics"]["perfectly_closed_loop_claim"])

    def test_graph_cycles_and_validation(self):
        self.assertTrue(has_cycle({"one": ("one",)}))
        self.assertTrue(has_cycle({"a": ("b",), "b": ("a",)}))
        self.assertFalse(has_cycle({"a": ("b", "c"), "b": ("c",), "c": ()}))
        for graph in ({"a": ("b",)}, {"a": "a"}, {0: ()}):
            with self.subTest(graph=graph), self.assertRaises(ValueError):
                has_cycle(graph)

    def test_coupled_input_and_determinism(self):
        self.assertEqual(run(99, 24, 0.5), run(99, 24, 0.5))
        self.assertEqual(run(ticks=8, retired_demand=[0] * 8)["series"]["served"], [0] * 8)
        for kwargs in (dict(seed=-1), dict(seed=True), dict(ticks=129), dict(ticks=7),
                       dict(severity=float("inf")), dict(profile=None),
                       dict(retired_demand=[0] * 23), dict(retired_demand=[False] * 24),
                       dict(retired_demand=[float("nan")] * 24)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                run(**kwargs)
