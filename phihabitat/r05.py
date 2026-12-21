"""Synthetic latent indicators, sensor witnesses, and observed data gaps."""
import math
import random
from statistics import median

# Arbitrary offsets in a unitless scenario space; these are not calibrations.
_OFFSETS = {
    "terrestrial": (0.33, 0.22), "remote": (0.38, 0.28), "underwater": (0.30, 0.20),
    "orbital": (0.41, 0.33), "lunar": (0.35, 0.30), "interplanetary": (0.42, 0.36),
}
_FAULTS = ("profile", "none", "single", "shared")
LIMITATIONS = ("All values are normalized synthetic indicators. Attenuation and thresholds "
               "are abstract model controls, not shielding, radiation exposure, operational "
               "temperature, alarm guidance, environmental safety, or any hardware action.")


def run(seed=0, ticks=24, severity=0.0, profile="terrestrial", *, fault="profile"):
    """Model an event and its noisy, sometimes absent observation independently."""
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be uint32")
    if type(ticks) is not int or not 8 <= ticks <= 128:
        raise ValueError("ticks must lie in [8, 128]")
    if type(severity) not in (float, int) or not 0.0 <= severity <= 1.0:
        raise ValueError("severity outside synthetic bounds [0, 1]")
    if type(profile) is not str or profile not in _OFFSETS:
        raise ValueError("unknown synthetic profile")
    if fault not in _FAULTS:
        raise ValueError("unknown synthetic sensor fault")
    rng = random.Random(seed)
    base_t, base_r = _OFFSETS[profile]
    onset = ticks // 4
    end = 3 * ticks // 4
    noise_bound = 0.02
    bias = (-0.03, 0.02, 0.08)
    attenuation = 0.56
    threshold = 0.43
    core = ("temperature_latent", "radiation_latent", "radiation_attenuated_latent",
            "temperature_inferred", "radiation_inferred", "inference_available",
            "disagreement", "synthetic_truth_excursion", "toy_detection")
    channels = tuple(k+str(c) for c in (1, 2, 3) for k in
                     ("sensor_available_", "temperature_observed_", "radiation_observed_"))
    series = {k: [] for k in core + channels}
    truth_time = detection_time = None
    false_positives = 0
    thermal_errors = []
    failures = []
    prior_t = prior_r = 0.0
    for i in range(ticks):
        disrupted = onset <= i < end
        temp = base_t + 0.045*math.sin(i*math.tau/12) + 0.43*severity*int(disrupted)
        latent = base_r + 0.05*math.cos(i*math.tau/10) + 0.85*severity*int(disrupted)
        received = attenuation * latent
        t_obs, r_obs = [], []
        for j in range(3):
            common_loss = disrupted and fault == "shared"
            single_loss = disrupted and fault == "single" and j == 1
            patterned_dropout = disrupted and fault == "profile" and (i + j) % 8 == 0
            missing = common_loss or single_loss or patterned_dropout
            extra_bias = 0.09*severity if disrupted and fault == "profile" and j == 2 else 0.0
            t = temp + bias[j] + rng.uniform(-noise_bound, noise_bound) + extra_bias
            r = received + bias[j] + rng.uniform(-noise_bound, noise_bound) + extra_bias
            if not missing:
                t_obs.append(t)
                r_obs.append(r)
            series[f"sensor_available_{j+1}"].append(int(not missing))
            series[f"temperature_observed_{j+1}"].append(0.0 if missing else t)
            series[f"radiation_observed_{j+1}"].append(0.0 if missing else r)
        available = bool(r_obs)
        if available:
            prior_t, prior_r = median(t_obs), median(r_obs)
            thermal_errors.append((prior_t-temp)**2)
        else:
            failures.append(i)
        disagreement = max(r_obs)-min(r_obs) if len(r_obs) >= 2 else 0.0
        truth = received > threshold
        detected = available and prior_r > threshold
        if truth and truth_time is None:
            truth_time = i
        if detected and truth and detection_time is None:
            detection_time = i
        if detected and not truth:
            false_positives += 1
        variables = (temp, latent, received, prior_t, prior_r, int(available), disagreement,
                     int(truth), int(detected))
        for key, value in zip(core, variables):
            series[key].append(value)
    latency = detection_time-truth_time if detection_time is not None else None
    return {"series": series,
            "metrics": {"model": "r05.v1", "declared_fault": fault,
                        "event_window": [onset, end], "all_sensors_missing_ticks": failures,
                        "first_synthetic_excursion": truth_time,
                        "first_coincident_observation": detection_time,
                        "detection_latency_ticks": latency,
                        "false_positive_ticks": false_positives,
                        "unobserved_excursion_ticks": sum(int(t and not v) for t, v in zip(
                            series["synthetic_truth_excursion"], series["inference_available"])),
                        "peak_sensor_disagreement": max(series["disagreement"]),
                        "temperature_inference_rmse": (math.sqrt(math.fsum(thermal_errors)/len(thermal_errors))
                                                       if thermal_errors else None),
                        "abstract_attenuation_factor": attenuation,
                        "per_sensor_noise_half_width": noise_bound,
                        "default_bias_span": max(bias)-min(bias)},
            "accounting": [], "limitations": LIMITATIONS}
