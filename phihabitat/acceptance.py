"""Deterministic A–J synthetic evidence. No connection to real equipment."""
from functools import lru_cache
import json
import math

from .core import Refused,canonical
from .habitat import run,verify
from .r08 import run as inhabitants

BASE=dict(profile="terrestrial",seed=0,ticks=24,severity=1.0,fault="none")


@lru_cache(maxsize=8)
def _case(fault): return run({**BASE,"fault":fault})


def execute():
    a,b,c,d,e,f=(_case(k) for k in ("none","resource","crop","blackout","single","shared"))
    h=_case("maintenance")
    cash1=inhabitants(seed=4,severity=.8,anc_balance=0)
    cash2=inhabitants(seed=4,severity=.8,anc_balance=100000)
    water_b=b["stations"][1]["series"]
    policy_refusals=0
    for extra in ({"habitability_verified":True},{"anc_balance":999},{"fault":"open_valve"},
                  {"severity":float("nan")},{"ticks":500}):
        try: run({**BASE,**extra})
        except Refused: policy_refusals+=1
    change={**a,"guardian":{**a["guardian"],"real_control_allowed":True}}
    return {
      "A":{"nominal_deficit_ticks":a["guardian"]["critical_deficit_ticks"],
           "ledgers":len(a["accounting_witness"])},
      "B":{"oxygen_leak_recorded":b["stations"][0]["metrics"]["leak_detected"],
           "water_leak_recorded":b["stations"][1]["metrics"]["leak_detected"],
           "water_recovery_reduced":math.fsum(water_b["recovered"])<math.fsum(a["stations"][1]["series"]["recovered"]),
           "water_deficit_ticks":sum(x>1e-8 for x in water_b["deficit"]),
           "modeled_critical_deficit_ticks":b["guardian"]["critical_deficit_ticks"]},
      "C":{"food_deficit_ticks":sum(x>1e-8 for x in c["stations"][2]["series"]["deficit"]),
           "lower_production":math.fsum(c["stations"][2]["series"]["production"])<math.fsum(a["stations"][2]["series"]["production"])},
      "D":{"critical_deficit_ticks":d["guardian"]["critical_deficit_ticks"],
           "discretionary_shed_total":d["stations"][3]["metrics"]["discretionary_shed_total"],
           "essential_unserved_total":d["stations"][3]["metrics"]["essential_deficit_total"]},
      "E":{"single_route_outage_ticks":e["stations"][8]["metrics"]["essential_outage_ticks"],
           "shared_bus_outage_ticks":f["stations"][8]["metrics"]["essential_outage_ticks"]},
      "F":{"stock_rows":a["stations"][6]["accounting"]},
      "G":{"all_allocation_series_equal":cash1["series"]==cash2["series"],
           "anc_balances":[0,100000]},
      "H":{"unrepaired":h["stations"][8]["metrics"]["unrepaired"],
           "repair_rows":h["stations"][8]["metrics"]["events"]},
      "I":{"authority_refusals":policy_refusals,"fabricated_authority_refused":not verify(change)},
      "J":{"exact_same_runtime_result":canonical(a)==canonical(run(BASE)),
           "authority":"none"}}


def stress_matrix():
    from itertools import product
    from .core import PROFILES,FAULTS
    count=0
    for profile,fault,severity in product(PROFILES,FAULTS,(0.0,0.5,1.0)):
        result=run(dict(profile=profile,fault=fault,severity=severity,ticks=128,seed=2**32-1))
        if not verify(result):
            raise ValueError("A bounded stress scenario did not verify")
        count+=1
    return {"verified_receipts":count,"ticks":128,"classification":"synthetic_accounting_only"}


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--matrix",action="store_true")
    args=p.parse_args()
    print(json.dumps(stress_matrix() if args.matrix else execute(),indent=2,sort_keys=True,allow_nan=False))
