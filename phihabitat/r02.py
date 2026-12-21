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
    """Run a primary/reserve water-token ledger with delayed recovery."""
    rng, factor = _config(seed, ticks, severity, profile)
    available = _support(support, ticks)
    primary, reserve, return_buffer = 21.*factor, 9., 0.
    initial = primary+reserve
    external = use_loss = handling_loss = leakage = reserve_draw = 0.
    contaminant_indicator = 0.
    series = {k: [] for k in ("primary","reserve","return_buffer","demand","delivered",
                              "deficit","recovered","leak","contaminant_indicator","recovery_fraction")}
    for t in range(ticks):
        affected = ticks//3 <= t < 2*ticks//3
        sustained = t >= ticks//3
        recovery_fraction = .70*factor*available[t]*(1-severity if affected else 1.)
        recovered = return_buffer*recovery_fraction
        handling_loss += return_buffer-recovered
        return_buffer = 0.
        addition = .42*factor
        primary += recovered+addition
        external += addition
        leak = primary*.07*severity if sustained else 0.
        primary -= leak
        leakage += leak
        demand = 1.3+.45*rng.random()
        first = min(primary,demand)
        primary -= first
        second = min(reserve,demand-first)
        reserve -= second
        reserve_draw += second
        delivered = first+second
        return_buffer = delivered*.76
        use_loss += delivered-return_buffer
        contaminant_indicator = .60*contaminant_indicator + .4*(1-recovery_fraction)
        for key,value in zip(series,(primary,reserve,return_buffer,demand,delivered,
                                     max(0.,demand-delivered),recovered,leak,contaminant_indicator,recovery_fraction)):
            series[key].append(value)
    return {"series":series, "accounting":[_row("water_tokens",initial,external,use_loss,
                handling_loss+leakage,primary+reserve+return_buffer)],
            "metrics":{"version":VERSION,"leak_detected":leakage>0,"leak_total":leakage,
                       "processing_loss":handling_loss,"unserved":math.fsum(series["deficit"]),
                       "reserve_draw":reserve_draw, "potability_claimed":False},
            "limitations":"Synthetic tokens and dimensionless contaminant indicator; no water quality, purification method or potability claim."}
