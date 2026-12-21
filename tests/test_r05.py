import math
import unittest

from phihabitat.r05 import run


class ObservationTests(unittest.TestCase):
    def test_observation_receipts_and_replay(self):
        x = run(seed=18, ticks=40, profile="lunar", severity=0.9)
        self.assertEqual(x, run(seed=18, ticks=40, profile="lunar", severity=0.9))
        self.assertNotEqual(x, run(seed=19, ticks=40, profile="lunar", severity=0.9))
        self.assertTrue(all(len(v)==40 and all(map(math.isfinite,v)) for v in x["series"].values()))
        self.assertTrue(all(b <= a for a,b in zip(x["series"]["radiation_latent"],
                                                  x["series"]["radiation_attenuated_latent"])))
        self.assertGreater(x["metrics"]["peak_sensor_disagreement"], 0)
        self.assertIsNotNone(x["metrics"]["first_synthetic_excursion"])
        self.assertIsNotNone(x["metrics"]["detection_latency_ticks"])
        self.assertEqual(x["accounting"], [])

    def test_single_sensor_failure_and_shared_loss_differ(self):
        args = {"seed": 10, "ticks": 24, "severity": 1, "profile": "orbital"}
        s = run(**args, fault="single")
        c = run(**args, fault="shared")
        self.assertEqual(s["series"]["sensor_available_2"][8], 0)
        self.assertEqual(s["series"]["inference_available"][8], 1)
        self.assertEqual(c["series"]["inference_available"][8], 0)
        self.assertEqual(c["series"]["toy_detection"][8], 0)
        self.assertGreater(c["metrics"]["unobserved_excursion_ticks"], 0)
        self.assertIsNone(c["metrics"]["detection_latency_ticks"])
        self.assertEqual(s["series"]["radiation_attenuated_latent"],
                         c["series"]["radiation_attenuated_latent"])

    def test_invalid_inputs_fail_closed(self):
        for kw in ({"ticks": 7}, {"ticks": True}, {"profile": "other"},
                   {"severity": math.nan}, {"severity": False},
                   {"seed": 2**32}, {"fault": "custom"}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                run(**kw)
