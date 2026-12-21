"""Fault graph and simulated repair scheduling, with no real command path."""
from .core import admit,witness,Refused

# Each tuple in a node's value is one OR group. All groups must be supplied.
NETWORK={"bus":(), "route_a":(("bus",),),"route_b":(("bus",),),
         "essential_service":(("route_a","route_b"),),"storage":(("bus",),),
         "compute":(("essential_service",),("storage",))}
COST={"bus":3,"route_a":1,"route_b":1,"essential_service":2,"storage":2,"compute":1}
ORDER=("bus","route_a","route_b","essential_service","storage","compute")


def service_health(failures, graph=NETWORK):
    if type(graph) is not dict or not 1<=len(graph)<=32 or not set(failures)<=set(graph):
        raise Refused("Unbounded or invalid dependency graph")
    result={}
    active=set()

    def visit(node):
        if node in result:return result[node]
        if node in active or node not in graph: raise Refused("Cycle or missing dependency")
        active.add(node)
        groups=graph[node]
        if len(groups)>8 or any(not 1<=len(group)<=8 for group in groups):
            raise Refused("Unbounded dependency edges")
        witnesses=[[visit(x) for x in group] for group in groups]
        active.remove(node)
        result[node]=node not in failures and all(any(w) for w in witnesses)
        return result[node]

    for node in graph: visit(node)
    return result


def simulate(seed=0,ticks=24,severity=0.0,profile="terrestrial",fault="maintenance",repair_budget=4):
    cfg=admit(dict(seed=seed,ticks=ticks,severity=severity,profile=profile,fault=fault))
    if type(repair_budget) is not int or not 0<=repair_budget<=6: raise Refused("Invalid simulated repair budget")
    budget=repair_budget; failures=set(); events=[]; unresolved_cascade=0
    series={key:[] for key in ("essential_service","route_a","route_b","compute","offline_count","repair_budget")}
    for tick in range(cfg.ticks):
        if tick==cfg.ticks//4 and cfg.severity>0:
            additions={"none":(), "single":("route_a",),"shared":("bus",),
                       "blackout":("bus",),"maintenance":("bus","route_a","storage")}.get(cfg.fault,())
            failures.update(additions)
            if additions: events.append(dict(tick=tick,event="synthetic_fault",components=list(additions)))
        # One simulated team; one action only in an explicit maintenance window.
        if tick>cfg.ticks//4 and tick%4==0:
            for part in ORDER:
                if part not in failures: continue
                deps_satisfied=all(any(service_health(failures)[up] for up in group) for group in NETWORK[part])
                if COST[part]<=budget and deps_satisfied:
                    failures.remove(part);budget-=COST[part]
                    events.append(dict(tick=tick,event="simulated_repair",component=part,cost=COST[part]))
                    break
        health=service_health(failures)
        for key in ("essential_service","route_a","route_b","compute"):
            series[key].append(int(health[key]))
        unavailable=sum(not value for value in health.values())
        series["offline_count"].append(unavailable)
        series["repair_budget"].append(budget)
        unresolved_cascade+=max(0,unavailable-len(failures))
    return {"series":series,"metrics":{"events":events,"unrepaired":sorted(failures),
            "cascade_component_ticks":unresolved_cascade,
            "essential_outage_ticks":series["essential_service"].count(0),
            "redundancy_shared_parent":"bus","simulated_teams":1},
            "accounting":[witness("synthetic_repair_credits",repair_budget,0,repair_budget-budget,0,budget)],
            "limitations":"A bounded logical graph and fictional repair credits; no human crews or real operations."}


def run(seed=0,ticks=24,severity=0.0,profile="terrestrial"):
    return simulate(seed,ticks,severity,profile)
