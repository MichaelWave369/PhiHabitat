"""R06: dimensionless modal dynamics, not a structural or gravity design."""

import math
import random


MODEL_VERSION = "phihabitat.r06.v1"
# Arbitrary scenario labels select toy coefficient families, not physical calibrations.
_PROFILES = {name: i for i, name in enumerate(
    ("terrestrial", "remote", "underwater", "orbital", "lunar", "interplanetary")
)}


def _advance(q, v, stiffness, damping, duration, divisions):
    """Classical RK4 of position, velocity and dissipated work."""
    dt = duration / divisions
    state = (q, v, 0.0)

    def rate(s):
        x, u, _ = s
        return u, -stiffness * x - damping * u, damping * u * u

    for _ in range(divisions):
        a = rate(state)
        b = rate(tuple(x + dt * dx / 2 for x, dx in zip(state, a)))
        c = rate(tuple(x + dt * dx / 2 for x, dx in zip(state, b)))
        d = rate(tuple(x + dt * dx for x, dx in zip(state, c)))
        state = tuple(x + dt * (p + 2 * r + 2 * s + t) / 6
                      for x, p, r, s, t in zip(state, a, b, c, d))
    return state


def _reference(q, v, stiffness, damping, duration):
    rate = damping / 2
    w = math.sqrt(stiffness - rate * rate)
    b = (v + rate * q) / w
    cosine, sine = math.cos(w * duration), math.sin(w * duration)
    decay = math.exp(-rate * duration)
    x = q * cosine + b * sine
    return decay * x, decay * (-q * w * sine + b * w * cosine - rate * x)


def _energy(q, v, stiffness):
    return (v * v + stiffness * q * q) / 2


def run(seed=0, ticks=24, severity=0.0, profile="terrestrial"):
    """Return normalized oscillator traces sampled every 0.2 model-time units."""
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be a uint32")
    if type(ticks) is not int or not 8 <= ticks <= 128:
        raise ValueError("ticks must be an integer from 8 to 128")
    if type(severity) not in (int, float) or not 0 <= severity <= 1:
        raise ValueError("severity must be in [0, 1]")
    if type(profile) is not str or profile not in _PROFILES:
        raise ValueError("unknown synthetic profile")
    scenario = _PROFILES[profile]
    # Unit modal mass; k are the eigenvalues of the diagonal modal operator.
    ks = (1.35 + 0.12 * scenario, 3.15 + 0.16 * scenario)
    cs = (0.22, 0.28)
    rng = random.Random(seed)
    qs = [0.32 + 0.04 * rng.random(), -0.16 - 0.04 * rng.random()]
    vs = [0.08, -0.04]
    begin = math.fsum(_energy(q, v, k) for q, v, k in zip(qs, vs, ks))
    energy = begin
    losses = []
    additions = 0.0
    removals = 0.0
    residuals = []
    series = {key: [] for key in ("mode_1", "mode_2", "mechanical_energy",
                                   "damping_loss", "impulse_work", "energy_residual")}
    for tick in range(ticks):
        step_work = 0.0
        if tick == ticks // 3:
            for i, fraction in enumerate((0.75, 0.25)):
                old = vs[i]
                vs[i] += fraction * severity
                step_work += (vs[i] ** 2 - old ** 2) / 2
            additions += max(0.0, step_work)
            removals += max(0.0, -step_work)
        step_loss = 0.0
        for i in range(2):
            qs[i], vs[i], loss = _advance(qs[i], vs[i], ks[i], cs[i], 0.2, 4)
            step_loss += loss
        losses.append(step_loss)
        end = math.fsum(_energy(q, v, k) for q, v, k in zip(qs, vs, ks))
        residual = end - (energy + step_work - step_loss)
        residuals.append(residual)
        energy = end
        for key, number in zip(series, (*qs, energy, step_loss, step_work, residual)):
            series[key].append(number)
    q_ref, v_ref = _reference(0.4, -0.15, ks[0], cs[0], 2)
    errors = []
    for divisions in (8, 16, 32):
        q, v, _ = _advance(0.4, -0.15, ks[0], cs[0], 2, divisions)
        errors.append(math.hypot(q - q_ref, v - v_ref))
    loss_total = math.fsum(losses)
    residual = energy - (begin + additions - removals - loss_total)
    # Separately reported normalized a = w^2 r identity, not a setting or coupling.
    rotation_pairs = [(0.25, 0.2), (0.5, 0.2), (0.25, 0.4)]
    return {
        "series": series,
        "metrics": {
            "model_version": MODEL_VERSION,
            "time_unit": "dimensionless_model_time",
            "energy_unit": "dimensionless_energy",
            "modal_eigenvalues": list(ks),
            "natural_angular_frequencies": [math.sqrt(k) for k in ks],
            "damped_angular_frequencies": [math.sqrt(k - (c / 2) ** 2)
                                           for k, c in zip(ks, cs)],
            "excitation": {"kind": "single_distributed_impulse", "tick_index": ticks // 3,
                           "modal_loading_shares": [0.75, 0.25]},
            "convergence": {"divisions": [8, 16, 32], "phase_space_errors": errors,
                            "observed_orders": [math.log2(a / b)
                                                for a, b in zip(errors, errors[1:])]},
            "rotation_identity_examples": [{"normalized_rate": w, "normalized_radius": r,
                                            "normalized_acceleration": w * w * r}
                                           for w, r in rotation_pairs],
            "maximum_absolute_step_residual": max(map(abs, residuals)),
            "energy_accounting_within_tolerance": abs(residual) <= 1e-6
                and max(map(abs, residuals)) <= 1e-6,
            "accounting_absolute_tolerance": 1e-6,
        },
        "accounting": [{"resource": "modal_mechanical_energy_dmu", "initial": begin,
                        "input": additions, "output": removals, "loss": loss_total,
                        "final": energy, "residual": residual}],
        "limitations": "Synthetic, dimensionless, linear two-mode oscillator only. "
        "Uncoupled modes and an analytic underdamped reference do not establish structural, "
        "gravity, construction, flight, or occupancy safety. Rotation examples are standalone "
        "mathematical ratios, not operating settings.",
    }
