"""R08 dimensionless synthetic access and compute accounting. No real controls."""
import math
import random


MODEL = "phihabitat.synthetic_access.v1"
MAX_UNITS = 1_000_000.0
# Scenario labels identify arbitrary synthetic fixtures, not real environments.
PROFILES = {"terrestrial": (12, 21.0), "remote": (9, 15.0),
            "underwater": (7, 12.0), "orbital": (6, 11.0),
            "lunar": (8, 13.0), "interplanetary": (5, 9.0)}


def _units(value, *, limit=MAX_UNITS):
    if type(value) not in (int, float) or not 0 <= value <= limit:
        raise ValueError("Expected a finite and bounded nonnegative synthetic value")
    return float(value)


def allocate(capacity, biological_demands, infrastructure=0.0, discretionary=0.0):
    """Allocate one synthetic tick, by priority and proportional need within class.

    The input has no place for identity, reputation, status, wealth or ANC.
    """
    available = _units(capacity)
    if type(biological_demands) not in (list, tuple) or not 1 <= len(biological_demands) <= 64:
        raise ValueError("Expected between one and 64 synthetic demand groups")
    demands = tuple(_units(x) for x in biological_demands)
    infra = _units(infrastructure)
    optional = _units(discretionary)
    demand_total = math.fsum(demands)
    biological_budget = min(demand_total, available)
    ratio = biological_budget / demand_total if demand_total else 1.0
    shares = [need * ratio for need in demands]
    remaining = available - biological_budget
    essential = min(remaining, infra)
    remaining -= essential
    extra = min(remaining, optional)
    missing = demand_total - biological_budget
    return {"biological_assigned": shares, "biological_shortfall": missing,
            "infrastructure_assigned": essential, "infrastructure_shortfall": infra - essential,
            "discretionary_assigned": extra, "unused": remaining - extra,
            "biological_fraction": ratio, "critical_deficit": missing > 0.0}


def network_available(path_a, path_b, shared_dependency):
    """Logical availability only; the two routes depend on the same shared node."""
    if any(type(x) is not bool for x in (path_a, path_b, shared_dependency)):
        raise ValueError("Every synthetic path flag must be a boolean")
    return shared_dependency and (path_a or path_b)


def run(seed=0, ticks=24, severity=0.0, profile="terrestrial", *, capacity=None, anc_balance=0.0):
    if type(seed) is not int or not 0 <= seed < 2**32 or type(ticks) is not int or not 8 <= ticks <= 128:
        raise ValueError("Bad seed or tick count")
    stress = _units(severity, limit=1.0)
    treasury = _units(anc_balance)
    if type(profile) is not str or profile not in PROFILES:
        raise ValueError("Unrecognized synthetic profile")
    group_size, base_capacity = PROFILES[profile]
    if capacity is None:
        caps = None
    elif type(capacity) in (list, tuple):
        if len(capacity) != ticks:
            raise ValueError("Synthetic capacity series must match ticks")
        caps = [_units(value) for value in capacity]
    else:
        caps = [_units(capacity)] * ticks

    rng = random.Random(seed)
    series = {key: [] for key in ("available_capacity", "biological_demand", "biological_served",
              "biological_shortfall", "essential_infrastructure_served", "infrastructure_shortfall",
              "discretionary_scheduled", "compute_delivered", "compute_heat_proxy", "unused_capacity",
              "network_available", "path_a_available", "path_b_available", "shared_dependency_available",
              "living_space_use", "rest_space_use", "social_space_use", "wellbeing_proxy")}
    heat = 0.0
    for tick in range(ticks):
        fault = tick >= ticks//3 and tick < ticks//3 + max(2, ticks//4)
        inhabitants = group_size + (tick // 5) % 2
        dwelling = 0.45 + 0.20*rng.random()
        resting = 0.10 + 0.15*rng.random()
        social = 1.0 - dwelling - resting
        groups = (0.6*inhabitants + .25*rng.random(), .4*inhabitants + .2*rng.random())
        available = caps[tick] if caps is not None else max(0.0, base_capacity*(1.0-stress*(0.9 if fault else .15)))
        path_a = not (fault and stress >= 0.3)
        path_b = not (fault and stress >= 0.95)
        shared = not (fault and stress >= 0.65)
        online = network_available(path_a, path_b, shared)
        infra_need = 1.4 + .4*rng.random()
        workload = 2.0 + 2.0*rng.random()
        allocation = allocate(available, groups, infra_need, workload)
        biological = math.fsum(allocation["biological_assigned"])
        delivered = allocation["discretionary_assigned"] if online else 0.0
        unused = allocation["unused"] + allocation["discretionary_assigned"] - delivered
        heat = .7*heat + .3*delivered
        essential_ratio = allocation["infrastructure_assigned"]/infra_need
        proxy = .75*allocation["biological_fraction"] + .15*essential_ratio + .1*social
        values = (available, math.fsum(groups), biological, allocation["biological_shortfall"],
                  allocation["infrastructure_assigned"], allocation["infrastructure_shortfall"],
                  allocation["discretionary_assigned"], delivered, heat, unused, float(online),
                  float(path_a), float(path_b), float(shared), dwelling, resting, social, proxy)
        for key, value in zip(series, values):
            series[key].append(value)

    supplied = math.fsum(series["available_capacity"])
    consumed = math.fsum(math.fsum(series[k]) for k in
                         ("biological_served", "essential_infrastructure_served", "compute_delivered"))
    returned = math.fsum(series["unused_capacity"])
    critical = sum(x > 0 for x in series["biological_shortfall"])
    return {"series": series,
            "metrics": {"model_version": MODEL, "essential_allocation_status":
                        "UNRESOLVED_CRITICAL_DEFICIT" if critical else "MODELED_DEMAND_MET",
                        "critical_deficit_ticks": critical,
                        "infrastructure_shortfall_ticks": sum(x > 0 for x in series["infrastructure_shortfall"]),
                        "network_outage_ticks": ticks - int(math.fsum(series["network_available"])),
                        "capacity_consumed_units": consumed, "capacity_returned_units": returned,
                        "compute_energy_units": math.fsum(series["compute_delivered"]),
                        "shared_dependency": "synthetic_shared_backbone",
                        "optional_economy": {"mode": "preview_only_no_transactions", "synthetic_balance": treasury}},
            "accounting": [{"resource": "synthetic_service_capacity", "initial": 0.0, "input": supplied,
                            "output": math.fsum((consumed, returned)), "loss": 0.0, "final": 0.0,
                            "residual": math.fsum((supplied, -consumed, -returned))}],
            "limitations": "Arbitrary synthetic units and ticks; no physiological thresholds, clinical wellbeing measurement, actual networking, transactions, or real resource control."}
