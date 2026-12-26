"""
Optional Time-Domain Reflectometry (TDR) Python Simulator.

NOTE: Hardware TDR requires nanosecond-scale timing/sampling (>= 10 MSPS),
which the ESP32 + ADS1115 (860 SPS) cannot provide. This module is strictly
a Python simulation for educational comparison.
"""

from typing import Tuple
import numpy as np


def simulate_tdr_waveform(
    fault_distance_m: float,
    fault_type: str = "open_circuit",
    v_p: float = 1.7e8,
    total_length_m: float = 2000.0,
    fs_hz: float = 100e6,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Simulate a 100 MSPS TDR pulse reflection waveform.
    Returns: (time_s, voltage_v, estimated_distance_m)
    """
    t_max = 2.5 * (2.0 * total_length_m / v_p)
    t = np.arange(0.0, t_max, 1.0 / fs_hz)
    v = np.zeros_like(t)

    # Incident pulse at t = 0..50ns
    v[(t >= 0) & (t <= 50e-9)] = 1.0

    # Reflection coefficient
    if fault_type == "open_circuit":
        gamma = 0.95
    elif fault_type in ("short_circuit", "line_to_ground", "line_to_line"):
        gamma = -0.90
    else:
        gamma = 0.0

    t_refl = 2.0 * fault_distance_m / v_p
    if gamma != 0.0:
        mask = (t >= t_refl) & (t <= t_refl + 50e-9)
        v[mask] += gamma

    v += np.random.default_rng(42).normal(0.0, 0.02, size=t.shape)

    # Estimate distance from peak reflection after incident pulse
    search_mask = t > 100e-9
    if np.any(search_mask) and np.max(np.abs(v[search_mask])) > 0.3:
        idx = np.argmax(np.abs(v[search_mask]))
        t_peak = t[search_mask][idx]
        est_dist = 0.5 * v_p * t_peak
    else:
        est_dist = 0.0

    return t, v, float(est_dist)
