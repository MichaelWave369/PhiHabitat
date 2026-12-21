"""Hypothetical bookkeeping only. No physical quantities or operational settings."""
import math
import random

VERSION = "1.0.0"
PROFILES = {"terrestrial": 1., "remote": .90, "underwater": .81,
            "orbital": .79, "lunar": .74, "interplanetary": .68}


def _config(seed, ticks, severity, profile):
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed out of bounds")
    if type(ticks) is not int or not 8 <= ticks <= 128:
        raise ValueError("ticks out of bounds")
    if type(severity) not in (float, int) or not 0 <= severity <= 1:
        raise ValueError("severity out of bounds")
    if type(profile) is not str or profile not in PROFILES:
        raise ValueError("unsupported synthetic profile")
    return random.Random(seed), PROFILES[profile]


def _support(value, ticks):
    out = [value] * ticks if type(value) in (float, int) else value
    if (type(out) not in (list, tuple) or len(out) != ticks or
        any(type(x) not in (float, int) or not 0 <= x <= 1 for x in out)):
        raise ValueError("invalid support fractions")
    return list(out)


def _row(resource, initial, inputs, outputs, losses, final):
    expected = math.fsum((initial, inputs, -outputs, -losses))
    return dict(resource=resource, initial=initial, input=inputs, output=outputs,
                loss=losses, final=final, residual=final-expected)



def run(seed=0, ticks=24, severity=0.0, profile="terrestrial", *, support=1.0):
    """Return dimensionless gas-token accounting with isolated sensor observations."""
    rng, factor = _config(seed, ticks, severity, profile)
    available = _support(support, ticks)
    start_o, start_c = 30. * factor, 10.
    oxygen, carbon = start_o, start_c
    total_use = total_regen = total_add = o_loss = c_loss = 0.
    series = {k: [] for k in ("oxygen", "carbon_dioxide", "oxygen_demand", "oxygen_served",
                                "oxygen_deficit", "sensor_oxygen", "sensor_valid", "leak")}
    for t in range(ticks):
        demand = 1.4 + .35 * rng.random()
        served = min(oxygen, demand)
        oxygen -= served
        carbon += served
        affected = t >= ticks//3
        regeneration = min(carbon, 1.35 * factor * available[t] * (1-.40*severity if affected else 1.))
        carbon -= regeneration
        addition = .45 * factor * available[t]
        oxygen += regeneration + addition
        leak_o = oxygen * .10 * severity if affected else 0.
        leak_c = carbon * .025 * severity if affected else 0.
        oxygen -= leak_o
        carbon -= leak_c
        o_loss += leak_o
        c_loss += leak_c
        total_use += served
        total_regen += regeneration
        total_add += addition
        gap = demand-served
        missing = affected and severity > 0 and (t % 4 == 0)
        observed = 0. if missing else max(0., oxygen + rng.uniform(-.1, .1))
        for key, value in zip(series, (oxygen,carbon,demand,served,gap,observed,
                                       float(not missing),leak_o+leak_c)):
            series[key].append(value)
    return {"series": series,
            "accounting": [_row("oxygen_tokens",start_o,total_regen+total_add,total_use,o_loss,oxygen),
                           _row("carbon_tokens",start_c,total_use,total_regen,c_loss,carbon),
                           _row("total_gas_tokens",start_o+start_c,total_add,0.,o_loss+c_loss,oxygen+carbon)],
            "metrics": {"version": VERSION, "unserved": math.fsum(series["oxygen_deficit"]),
                        "leak_total": o_loss+c_loss, "observations_missing": ticks-sum(series["sensor_valid"]),
                        "leak_detected": o_loss+c_loss>0, "sensor_drives_inventory": False},
            "limitations": "Abstract gas tokens, not actual gas amounts, composition, pressure, physiology or life-support guidance. Invalid sensor observations are masked zeros."}
