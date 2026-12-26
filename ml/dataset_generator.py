"""
Simulated Dataset Generator with Strict Group Holdout.

Holds out whole fault positions and unseen fault resistances from training
so the test set evaluates generalization to unseen cases.
"""

from typing import Tuple
import numpy as np
import pandas as pd
from sim.cable_model import CableSimulator, FAULT_TYPES, FaultScenario
from sim.physics_estimators import estimate_fault_physics


FEATURE_COLS = [
    "v_l1_n",
    "v_l2_n",
    "v_l3_n",
    "v_l1_l2",
    "i_test_a",
    "alpha_murray_filled",
    "alpha_valid",
    "c_l1_nf",
    "c_l2_nf",
    "c_l3_nf",
    "c_healthy_nf",
    "temp_c",
    "v_burst_std",
    "v_burst_ptp",
    "healthy_conductor_available",
]

TRAIN_POSITIONS = [100, 200, 400, 500, 600, 800, 900, 1000, 1200, 1300, 1400, 1600, 1700, 1800, 2000]
TEST_POSITIONS = [300, 700, 1100, 1500, 1900]

TRAIN_RF = [0.0, 10.0, 100.0, 1000.0, 10000.0]
TEST_RF = [25.0, 250.0, 2500.0]


def _generate_split(
    positions: list,
    rf_values: list,
    n_repeats: int,
    seed: int,
) -> pd.DataFrame:
    sim = CableSimulator(seed=seed)
    rng = np.random.default_rng(seed)
    rows = []

    for ftype in FAULT_TYPES:
        if ftype == "healthy":
            for _ in range(n_repeats * len(positions) // 2):
                temp = float(rng.uniform(15.0, 40.0))
                meas = sim.simulate_measurement(FaultScenario("healthy", 0.0, 0.0, False, temp, True))
                p_type, p_dist, p_status = estimate_fault_physics(meas)
                rows.append(_pack_row(meas, ftype, 0.0, 0.0, p_type, p_dist, p_status))
            continue

        for pos in positions:
            rfs = [0.0] if ftype == "open_circuit" else rf_values
            for rf in rfs:
                for _ in range(n_repeats):
                    temp = float(rng.uniform(15.0, 40.0))
                    intermittent = bool(rng.random() < 0.2)
                    healthy_avail = False if ftype == "short_circuit" else True
                    meas = sim.simulate_measurement(
                        FaultScenario(ftype, float(pos), float(rf), intermittent, temp, healthy_avail)
                    )
                    p_type, p_dist, p_status = estimate_fault_physics(meas)
                    rows.append(_pack_row(meas, ftype, float(pos), float(rf), p_type, p_dist, p_status))

    return pd.DataFrame(rows)


def _pack_row(meas, ftype, pos, rf, p_type, p_dist, p_status) -> dict:
    alpha = meas["alpha_murray"]
    row = dict(meas)
    row["alpha_murray_filled"] = -1.0 if np.isnan(alpha) else float(alpha)
    row["alpha_valid"] = 0.0 if np.isnan(alpha) else 1.0
    row["fault_type"] = ftype
    row["true_distance_m"] = pos
    row["true_rf_ohm"] = rf
    row["physics_type"] = p_type
    row["physics_dist_m"] = -1.0 if p_dist is None else float(p_dist)
    row["physics_valid"] = 0.0 if p_dist is None else 1.0
    row["physics_status"] = p_status
    return row


def generate_train_test_datasets(n_repeats_train: int = 4, n_repeats_test: int = 4) -> Tuple[pd.DataFrame, pd.DataFrame]:
    train_df = _generate_split(TRAIN_POSITIONS, TRAIN_RF, n_repeats_train, seed=42)
    test_df = _generate_split(TEST_POSITIONS, TEST_RF, n_repeats_test, seed=99)
    return train_df, test_df
