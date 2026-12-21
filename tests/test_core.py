import unittest
from phihabitat.core import admit,witness,Refused

class CoreTests(unittest.TestCase):
    def test_exact_synthetic_shape_and_bounds(self):
        cfg=dict(profile="orbital",seed=1,ticks=24,severity=.5,fault="blackout")
        self.assertEqual(admit(cfg).wire(),cfg)
        for change in (dict(device="a"),dict(anc_balance=2),dict(seed=True),dict(ticks=999),
                       dict(severity=float("inf")),dict(fault="open_pressure_valve")):
            with self.assertRaises(Refused): admit({**cfg,**change})

    def test_finite_ledger_values_not_inventory_manufacturing(self):
        self.assertEqual(witness("stock",5,2,3,1,3)["residual"],0)
        self.assertNotEqual(witness("stock",5,2,3,1,4)["residual"],0)
        with self.assertRaises(Refused): witness("stock",5,2,3,-1,5)
