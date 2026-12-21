"""Local synthetic composition with explicit normalized support relationships."""
from importlib import import_module
import math
from platform import python_version

from .core import admit, digest, TOLERANCE, Refused

TITLES=("Atmosphere","Water","Agriculture","Energy","Environmental monitoring",
        "Structural analogue","Circular materials","Inhabitants and compute","Maintenance and resilience")
STATIONS=[{"id":f"r{i+1:02}","title":name,"version":"1.0.0"} for i,name in enumerate(TITLES)]
DEPENDENCIES=[
 {"from":"r08","to":"r04","kind":"phase 1: frozen synthetic demand"},
 {"from":"r04","to":"r08","kind":"phase 2: allocated capacity replay, not feedback"},
 {"from":"r04","to":"r01","kind":"bounded energy support proxy"},
 {"from":"r04","to":"r02","kind":"bounded energy support proxy"},
 {"from":"r04","to":"r03","kind":"bounded energy support proxy"},
 {"from":"r02","to":"r03","kind":"bounded modeled water delivery fraction"},
 {"from":"r03","to":"r07","kind":"abstract retired material demand proxy"}]


def ratios(values,needs):
    return [min(1.0,max(0.0,x/y)) if y>0 else 1.0 for x,y in zip(values,needs)]


def run(candidate):
    req=admit(candidate)
    args=dict(seed=req.seed,ticks=req.ticks,profile=req.profile)
    s=req.severity
    f=req.fault if s>0 else "none"
    results={}
    pre=import_module(".r08",__package__).run(**args,severity=0)
    people=pre["series"]
    def station(n,setting=0,**extra):
        result=import_module(f".r{n:02}",__package__).run(**args,severity=setting,**extra)
        results[n]=result
        return result["series"]
    # Explicit arbitrary energy-token conversion, fixed across scenarios.
    token_cost=0.35
    e=station(4,s if f in ("blackout","single","shared") else 0,
              bio_demand=[v*token_cost for v in people["biological_demand"]],
              infra_demand=[(x+y)*token_cost for x,y in zip(people["essential_infrastructure_served"],people["infrastructure_shortfall"])],
              discretionary_demand=[v*token_cost for v in people["discretionary_scheduled"]],
              fault="shared" if f in ("blackout","shared") else "single" if f=="single" else "none")
    support=ratios(e["bio_served"],e["bio_demand"])
    atm=station(1,s if f=="resource" else 0,support=support)
    water=station(2,s if f=="resource" else 0,support=support)
    repair=import_module(".r09",__package__)
    food=station(3,s if f=="crop" else 0,energy_support=support,
                 water_support=ratios(water["delivered"],water["demand"]))
    station(5,s if f in ("resource","shared","single") else 0,
            fault="shared" if f=="shared" else "single" if f=="single" else "none")
    station(6,s if f=="maintenance" else 0)
    station(7,s if f in ("resource","maintenance") else 0,retired_demand=food["consumed"])
    station(8,0,capacity=[math.fsum(v)/token_cost for v in zip(e["bio_served"],e["infra_served"],e["discretionary_served"])])
    results[9]=repair.simulate(**args,severity=s,fault=f)
    assembled=[]
    receipts=[]
    for i,meta in enumerate(STATIONS,1):
        v=results[i]
        if any(len(values)!=req.ticks or any(type(x) not in (int,float) or not math.isfinite(x) for x in values)
               for values in v["series"].values()):
            raise Refused("Invalid subsystem trajectory")
        reconciled=[]
        for row in v["accounting"]:
            terms=[row[k] for k in ("initial","input","output","loss","final")]
            if any(type(x) not in (float,int) or not math.isfinite(x) or x<0 for x in terms):
                raise Refused("Invalid modeled stock")
            initial,inputs,output,loss,final=terms
            actual=math.fsum([final,-initial,-inputs,output,loss])
            # Oscillator quadrature is numerical integration, not an exact stock transfer.
            bound=1e-6 if i==6 else TOLERANCE
            if abs(actual)>bound or not math.isfinite(row["residual"]) or abs(row["residual"]-actual)>TOLERANCE:
                raise Refused("Independent stock reconciliation failed")
            receipts.append(dict(station=meta["id"],resource=row["resource"],recomputed_residual=actual,tolerance=bound))
            reconciled.append({**row,"independent_residual":actual,"tolerance":bound,
                               "classification":"numerical_accounting_only"})
        assembled.append({**meta,**v,"accounting":reconciled})
    # Per-tick flags deliberately do not homogenize unrelated resource units.
    deficit_ticks=sum(any(values[t]>TOLERANCE for values in
                    (atm["oxygen_deficit"], [max(0,d-y) for d,y in zip(water["demand"],water["delivered"])],
                     food["deficit"],e["unserved_bio"],e["unserved_infra"])) for t in range(req.ticks))
    payload=dict(schema="phihabitat.result.v1",configuration=req.wire(),stations=assembled,
                 model_assumption=dict(abstract_energy_tokens_per_service_token=token_cost),
                 dependencies=DEPENDENCIES,accounting_witness=receipts,
                 guardian=dict(authority="none",real_control_allowed=False,essential_access_economic=False,
                               numerical_accounting_passed=True,critical_deficit_ticks=deficit_ticks,
                               status="UNRESOLVED_CRITICAL_DEFICIT" if deficit_ticks else "NO_MODELED_RESOURCE_DEFICIT",
                               standalone_maintenance_unrepaired=results[9]["metrics"]["unrepaired"],
                               classification="synthetic_research_only",effective_fault=f))
    proof=dict(schema="phihabitat.receipt.v1",result_sha256=digest(payload),python=python_version(),
               tolerance=TOLERANCE,models={x["id"]:x["version"] for x in STATIONS})
    return {**payload,"receipt":{**proof,"receipt_sha256":digest(proof)}}


def verify(result):
    if type(result) is not dict or type(result.get("receipt")) is not dict:return False
    p=result["receipt"]
    try:
        return (p.get("schema")=="phihabitat.receipt.v1" and
                p.get("receipt_sha256")==digest({k:v for k,v in p.items() if k!="receipt_sha256"}) and
                p.get("result_sha256")==digest({k:v for k,v in result.items() if k!="receipt"}) and
                result.get("guardian",{}).get("real_control_allowed") is False and
                result.get("guardian",{}).get("classification")=="synthetic_research_only")
    except (ValueError,TypeError):
        return False
