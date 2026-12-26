"""
Physics-Based Fault Distance Estimators & Signal Conditioning.

Implements:
1. Murray loop bridge method (with healthy-conductor check)
2. Four-wire Kelvin voltage-drop method (with temperature compensation)
3. Capacitance-ratio method (for open circuits)
4. Offset calibration and MAD outlier rejection
"""

from typing import Dict, Optional, Tuple
import numpy as np


def offset_calibrate(raw_values: np.ndarray, offset: float) -> np.ndarray:
    """Subtract measured zero-current ADC offset."""
    return np.asarray(raw_values, dtype=float) - float(offset)


def mad_outlier_rejection(samples: np.ndarray, z_thresh: float = 3.0) -> np.ndarray:
    """Reject outliers using Median Absolute Deviation (MAD) and return inliers."""
    arr = np.asarray(samples, dtype=float)
    if arr.size < 3:
        return arr
    med = np.median(arr)
    mad = np.median(np.abs(arr - med))
    if mad < 1e-12:
        return arr
    modified_z = np.abs(arr - med) / (1.4826 * mad)
    inliers = arr[modified_z <= z_thresh]
    return inliers if inliers.size > 0 else arr


def murray_loop_distance(
    alpha: float,
    total_length_m: float = 2000.0,
    healthy_conductor_available: bool = True,
) -> Optional[float]:
    """
    Murray loop bridge: x = 2 * L * alpha, where alpha = R2 / (R1 + R2).
    Returns None if no healthy conductor is available or alpha is invalid.
    """
    if not healthy_conductor_available or alpha is None or np.isnan(alpha):
        return None
    if not (0.0 <= alpha <= 1.0):
        return None
    x = 2.0 * total_length_m * alpha
    if x < 0.0 or x > total_length_m:
        return None
    return float(x)


def four_wire_voltage_drop_distance(
    v_sense: float,
    i_test: float,
    r_per_m_nom: float = 0.01,
    temp_c: float = 25.0,
    t0_c: float = 25.0,
    alpha_t: float = 5e-5,
    total_length_m: float = 2000.0,
) -> Optional[float]:
    """
    4-wire Kelvin voltage-drop: x = V_sense / (2 * I_test * r(T)).
    Returns None if out of compliance or invalid.
    """
    if i_test <= 1e-6 or v_sense < 0.0:
        return None
    r_t = r_per_m_nom * (1.0 + alpha_t * (temp_c - t0_c))
    x = v_sense / (2.0 * i_test * r_t)
    if x > total_length_m * 1.05:
        return None
    return float(np.clip(x, 0.0, total_length_m))


def capacitance_ratio_distance(
    c_faulty_nf: float,
    c_healthy_nf: float,
    c_stray_nf: float = 0.12,
    total_length_m: float = 2000.0,
) -> Optional[float]:
    """
    Capacitance-ratio for open circuits:
    x = L * (C_faulty - C_stray) / (C_healthy - C_stray).
    """
    denom = c_healthy_nf - c_stray_nf
    if denom <= 1e-3:
        return None
    x = total_length_m * (c_faulty_nf - c_stray_nf) / denom
    if x < -50.0 or x > total_length_m * 1.05:
        return None
    return float(np.clip(x, 0.0, total_length_m))


def estimate_fault_physics(
    meas: Dict[str, float],
    total_length_m: float = 2000.0,
    v_compliance_v: float = 4.5,
) -> Tuple[str, Optional[float], str]:
    """
    Combined physics-based fault classifier and distance estimator.
    Returns: (predicted_fault_type, estimated_distance_m_or_None, status_message)
    """
    v_l1_n = meas["v_l1_n"]
    v_l1_l2 = meas["v_l1_l2"]
    i_test = meas["i_test_a"]
    c_l1 = meas["c_l1_nf"]
    c_healthy = meas["c_healthy_nf"]
    alpha = meas.get("alpha_murray", np.nan)
    healthy_avail = bool(meas.get("healthy_conductor_available", 1.0) > 0.5)
    temp_c = meas.get("temp_c", 25.0)

    # 1. Open circuit check (capacitance significantly lower than healthy, DC at compliance)
    if v_l1_n >= v_compliance_v * 0.98 and c_l1 < c_healthy * 0.96:
        x_cap = capacitance_ratio_distance(c_l1, c_healthy, total_length_m=total_length_m)
        if x_cap is None:
            return "open_circuit", None, "unable to locate"
        return "open_circuit", x_cap, "ok (capacitance-ratio)"

    # 2. Healthy check (all voltages at compliance, capacitance normal)
    if (
        v_l1_n >= v_compliance_v * 0.98
        and v_l1_l2 >= v_compliance_v * 0.98
        and abs(c_l1 - c_healthy) <= c_healthy * 0.04
    ):
        return "healthy", 0.0, "ok (healthy)"

    # 3. Short / L-G / L-L
    if v_l1_l2 < v_compliance_v * 0.98 and v_l1_n < v_compliance_v * 0.98:
        ftype = "short_circuit"
        v_sense = v_l1_n
    elif v_l1_l2 < v_compliance_v * 0.98:
        ftype = "line_to_line"
        v_sense = v_l1_l2
    else:
        ftype = "line_to_ground"
        v_sense = v_l1_n

    # Prefer Murray loop if healthy conductor is available
    x_murray = murray_loop_distance(alpha, total_length_m, healthy_avail)
    if x_murray is not None:
        return ftype, x_murray, "ok (murray-loop)"

    # Fallback to 4-wire voltage-drop
    x_vdrop = four_wire_voltage_drop_distance(
        v_sense, i_test, temp_c=temp_c, total_length_m=total_length_m
    )
    if x_vdrop is not None:
        return ftype, x_vdrop, "ok (4-wire-vdrop)"

    return ftype, None, "unable to locate"
