"""Dimensionless energy stock and priority allocation; never equipment control."""
import math
import random

# generation, storage capacity, essential reserve, biological demand, infrastructure demand
_PROFILES = {
    "terrestrial": (8.0, 22.0, 8.0, 2.7, 1.2),
    "remote": (6.5, 18.0, 7.0, 2.6, 1.5),
    "underwater": (7.0, 23.0, 9.0, 3.0, 1.6),
    "orbital": (8.5, 25.0, 9.0, 3.1, 1.6),
    "lunar": (7.0, 20.0, 8.0, 2.8, 1.4),
    "interplanetary": (6.2, 18.0, 8.0, 3.0, 1.7),
}
_FAULTS = ("profile", "none", "single", "shared")
LIMITATIONS = ("Dimensionless synthetic stock, path and demand model. A reserved stock is available "
               "to essential classes even during shortages; no design, sensor calibration, real "
               "temperature, operational life support, microgrid control, or equipment recommendation.")


def _number(x, low, high, name):
    if type(x) not in (int, float) or not low <= x <= high:
        raise ValueError(f"{name} outside synthetic bounds [{low}, {high}]")
    return float(x)


def _demands(value, ticks, default):
    if value is None:
        return default
    if type(value) in (list, tuple):
        if len(value) != ticks:
            raise ValueError("demand array must match ticks")
        return [_number(x, 0, 100, "demand") for x in value]
    return [_number(value, 0, 100, "demand")] * ticks


def run(seed=0, ticks=24, severity=0.0, profile="terrestrial", *,
        bio_demand=None, infra_demand=None, discretionary_demand=None, fault="profile"):
    """Simulate storage, shared generation paths, priority allocation and losses.

    Each demand override is a scalar or a vector of one request per tick. No
    economic status, identities, device controls or real units are admitted.
    """
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be uint32")
    if type(ticks) is not int or not 8 <= ticks <= 128:
        raise ValueError("ticks must lie in [8, 128]")
    severity = _number(severity, 0, 1, "severity")
    if type(profile) is not str or profile not in _PROFILES:
        raise ValueError("unknown synthetic profile")
    if fault not in _FAULTS:
        raise ValueError("unknown synthetic path fault")
    nominal, capacity, reserve, base_bio, base_infra = _PROFILES[profile]
    rng = random.Random(seed)
    bio = _demands(bio_demand, ticks, [base_bio + 0.15*(i % 3) for i in range(ticks)])
    infra = _demands(infra_demand, ticks, [base_infra + 0.15*(i % 4) for i in range(ticks)])
    discretionary = _demands(discretionary_demand, ticks,
                             [1.8 + 0.4*(i % 5) for i in range(ticks)])
    stocks = 0.55 * capacity
    initial = stocks
    heat = 0.0
    fields = ("generation_potential", "available_generation", "path_a_available",
              "path_b_available", "shared_source_available", "bio_demand",
              "infra_demand", "discretionary_demand", "bio_served", "infra_served",
              "discretionary_served", "unserved_bio", "unserved_infra",
              "unserved_discretionary", "storage", "essential_reserve",
              "critical_deficit", "curtailment", "transfer_loss", "heat_proxy")
    series = {k: [] for k in fields}
    onset = ticks // 4
    end = 3 * ticks // 4
    for i in range(ticks):
        event = onset <= i < end
        common_up = not (event and fault == "shared")
        a_up = common_up and not (event and fault == "single")
        b_up = common_up
        production = nominal * (0.85 + 0.15 * math.sin(i*math.tau/12) + 0.03*rng.random())
        if event and fault == "profile":
            production *= 1.0 - severity
        delivery = min(production, nominal*0.72*(int(a_up) + int(b_up)))
        transfer_loss = production - delivery
        available = stocks + delivery
        served_b = min(bio[i], available)
        available -= served_b
        served_i = min(infra[i], available)
        available -= served_i
        # A lower priority can neither displace higher-priority demand nor
        # deplete the reserve. Already-stored reserve can serve essentials.
        served_d = min(discretionary[i], max(0.0, available - reserve))
        available -= served_d
        stocks = min(capacity, available)
        shed = available - stocks
        b_missing = bio[i] - served_b
        i_missing = infra[i] - served_i
        heat = 0.70 * heat + 0.22 * served_b + 0.40 * served_i + 0.66 * served_d
        values = (production, delivery, int(a_up), int(b_up), int(common_up), bio[i],
                  infra[i], discretionary[i], served_b, served_i, served_d, b_missing,
                  i_missing, discretionary[i]-served_d, stocks, reserve,
                  int(b_missing + i_missing > 1e-12), shed, transfer_loss, heat)
        for key, value in zip(fields, values):
            series[key].append(value)
    incoming = math.fsum(series["generation_potential"])
    output = math.fsum(x for k in ("bio_served", "infra_served", "discretionary_served")
                       for x in series[k])
    loss = math.fsum(series["curtailment"] + series["transfer_loss"])
    return {"series": series,
            "metrics": {"model": "r04.v1", "declared_fault": fault,
                        "critical_deficit_ticks": sum(series["critical_deficit"]),
                        "essential_deficit_total": math.fsum(series["unserved_bio"]+series["unserved_infra"]),
                        "discretionary_shed_total": math.fsum(series["unserved_discretionary"]),
                        "capacity": capacity, "minimum_storage": min(series["storage"]),
                        "peak_heat_proxy": max(series["heat_proxy"]),
                        "independent_generation_credited": False,
                        "common_dependency": "shared_source"},
            "accounting": [{"resource": "abstract_energy", "initial": initial,
                            "input": incoming, "output": output, "loss": loss,
                            "final": stocks, "residual": stocks-(initial+incoming-output-loss)}],
            "limitations": LIMITATIONS}
