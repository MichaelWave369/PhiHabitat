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



def run(seed=0, ticks=24, severity=0.0, profile="terrestrial", *, water_support=1.0, energy_support=1.0):
    """Model abstract, delayed food reserve cohorts. No real cultivation."""
    rng, factor = _config(seed, ticks, severity, profile)
    water = _support(water_support,ticks)
    energy = _support(energy_support,ticks)
    reserve = initial = 14.*factor
    produced = consumed = loss = 0.
    pipeline = [0.]*ticks
    series = {k:[] for k in ("reserve","demand","consumed","deficit","production",
                             "discarded","water_support","energy_support","nutrient_proxy")}
    for t in range(ticks):
        # Food exists only when a modeled cohort matures, never when scheduled.
        realized = pipeline[t]
        reserve += realized
        produced += realized
        discard = reserve*.02
        reserve -= discard
        loss += discard
        demand = 1.1 + .4*rng.random()
        used = min(reserve,demand)
        reserve -= used
        consumed += used
        nutrient = .80 + .16*rng.random()
        affected = ticks//3 <= t < 2*ticks//3
        for delay, share in ((2,.65),(5,.35)):
            if t+delay < ticks:
                cohort_multiplier = 1-severity*(1. if delay==2 else .75) if affected else 1.
                pipeline[t+delay] += 1.85*factor*share*min(water[t],energy[t],nutrient)*cohort_multiplier
        for key,value in zip(series,(reserve,demand,used,demand-used,realized,discard,
                                     water[t],energy[t],nutrient)):
            series[key].append(value)
    return {"series":series, "accounting":[_row("food_tokens",initial,produced,consumed,loss,reserve)],
            "metrics":{"version":VERSION,"cohort_delays":[2,5],"unserved":math.fsum(series["deficit"]),
                       "production_total":produced,"minimum_reserve":min(series["reserve"]),
                       "modeled_replacement_tokens":math.fsum(series["deficit"]),
                       "initial_delay_verified":all(v==0 for v in series["production"][:2])},
            "limitations":"Synthetic food tokens and abstract diversity/delay only; no real crops, cultivation settings, personalized diet or nutritional sufficiency."}
