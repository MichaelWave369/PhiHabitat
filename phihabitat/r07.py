"""R07: conservative, explicitly lossy normalized material loop."""

import math
import random


MODEL_VERSION = "phihabitat.r07.v1"
_PROFILES = {name: i for i, name in enumerate(
    ("terrestrial", "remote", "underwater", "orbital", "lunar", "interplanetary")
)}
_TRANSFERS = {"inventory": ("service",), "service": ("waste", "export"),
              "waste": ("processing",), "processing": ("inventory", "loss"),
              "export": (), "loss": ()}


def has_cycle(graph):
    """Detect directed cycles, including a self-loop, within a bounded graph."""
    if type(graph) is not dict or len(graph) > 16:
        raise ValueError("expected a graph of at most 16 nodes")
    for node, edges in graph.items():
        if (type(node) is not str or type(edges) not in (tuple, list)
                or len(edges) > len(graph)
                or any(type(target) is not str or target not in graph for target in edges)):
            raise ValueError("invalid dependency edge")
    active, visited = set(), set()

    def visit(node):
        if node in active:
            return True
        if node in visited:
            return False
        active.add(node)
        cycle = any(visit(target) for target in graph[node])
        active.remove(node)
        visited.add(node)
        return cycle

    return any(visit(node) for node in graph)


def _finite_demand(values, ticks):
    if type(values) not in (tuple, list) or len(values) != ticks:
        raise ValueError("retired_demand must supply exactly ticks numeric values")
    if any(type(x) not in (int, float) or not 0 <= x <= 100 for x in values):
        raise ValueError("retired_demand values must be finite and in [0, 100]")
    return list(values)


def run(seed=0, ticks=24, severity=0.0, profile="terrestrial", *, retired_demand=None):
    """Retire demanded inventory; optional trace replaces the nominal demand schedule."""
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be a uint32")
    if type(ticks) is not int or not 8 <= ticks <= 128:
        raise ValueError("ticks must be an integer from 8 to 128")
    if type(severity) not in (int, float) or not 0 <= severity <= 1:
        raise ValueError("severity must be in [0, 1]")
    if type(profile) is not str or profile not in _PROFILES:
        raise ValueError("unknown synthetic profile")
    scenario = _PROFILES[profile]
    if retired_demand is None:
        rng = random.Random(seed)
        demand = [1.35 + 0.13 * scenario + 0.15 * rng.random() for _ in range(ticks)]
    else:
        demand = _finite_demand(retired_demand, ticks)
    usable, waste = 3.0, 0.5
    initial = usable + waste
    target_reserve = 1.0
    capacity = 0.85 + 0.08 * scenario
    export_fraction = 0.18
    nominal_recovery = 0.71 - 0.028 * scenario
    series = {key: [] for key in ("usable_inventory", "waste_inventory", "demand", "served",
                                  "unmet", "processed", "recovered", "external_input",
                                  "external_makeup_required", "exported", "irrecoverable_loss",
                                  "residual")}
    for tick, required in enumerate(demand):
        old_balance = usable + waste
        # Only inherited waste can be processed; current retirements incur a delay.
        outage = severity if ticks // 3 <= tick < 2 * ticks // 3 else 0.0
        processed = min(waste, 1.7 * (1.0 - outage))
        recovered = nominal_recovery * processed
        process_loss = processed - recovered
        waste -= processed
        usable += recovered
        # Record demand for external support independently from capacity of the toy source.
        makeup_required = max(0.0, required + target_reserve - usable)
        supplied = min(capacity, makeup_required)
        usable += supplied
        served = min(usable, required)
        usable -= served
        exported = export_fraction * served
        waste += served - exported
        residual = (usable + waste) - (old_balance + supplied - exported - process_loss)
        for key, number in zip(series, (usable, waste, required, served, required - served,
                                       processed, recovered, supplied, makeup_required,
                                       exported, process_loss, residual)):
            series[key].append(number)
    final = usable + waste
    total_in, total_out, total_loss = [math.fsum(series[x]) for x in
                                       ("external_input", "exported", "irrecoverable_loss")]
    residual = final - (initial + total_in - total_out - total_loss)
    return {
        "series": series,
        "metrics": {
            "model_version": MODEL_VERSION,
            "material_unit": "dimensionless_material_unit",
            "transition_graph": {key: list(value) for key, value in _TRANSFERS.items()},
            "contains_directed_cycle": has_cycle(_TRANSFERS),
            "perfectly_closed_loop_claim": False,
            "recovery_fraction": nominal_recovery,
            "external_makeup_requested": math.fsum(series["external_makeup_required"]),
            "external_makeup_delivered": total_in,
            "external_makeup_shortfall": math.fsum(
                needed - supplied for needed, supplied in zip(series["external_makeup_required"],
                                                              series["external_input"])),
            "unmet_material_demand": math.fsum(series["unmet"]),
            "max_absolute_step_residual": max(map(abs, series["residual"])),
            "accounting_absolute_tolerance": 1e-9,
            "mass_accounting_within_tolerance": abs(residual) <= 1e-9
                and max(map(abs, series["residual"])) <= 1e-9,
        },
        "accounting": [{"resource": "synthetic_circular_material_dmu", "initial": initial,
                        "input": total_in, "output": total_out, "loss": total_loss,
                        "final": final, "residual": residual}],
        "limitations": "Dimensionless single-material scenario with arbitrary efficiency, "
        "demand and caps; not a process design, resource forecast, biological model or proof "
        "of closed-loop operation. External makeup requests are unmet reserve targets plus "
        "service needs at a tick, not an independently measured cumulative resource requirement.",
    }
