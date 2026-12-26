"""
Python Dashboard for AI-Based Underground Cable Fault Localization Device.
Supports --demo mode (no hardware required) or live serial mode.
"""

import argparse
import json
from pathlib import Path
import joblib
import numpy as np
from ml.dataset_generator import FEATURE_COLS
from ml.train_and_evaluate import predict_with_uncertainty
from sim.cable_model import CableSimulator, FaultScenario
from sim.physics_estimators import estimate_fault_physics


def run_demo():
    artifacts = Path("ml/artifacts")
    rf_cls = joblib.load(artifacts / "rf_classifier.joblib")
    rf_hyb = joblib.load(artifacts / "rf_hybrid_regressor.joblib")

    sim = CableSimulator(seed=2026)
    demos = [
        FaultScenario("healthy", 0.0, 0.0),
        FaultScenario("line_to_ground", 700.0, 25.0),
        FaultScenario("line_to_line", 1500.0, 250.0),
        FaultScenario("open_circuit", 1100.0, 0.0),
        FaultScenario("short_circuit", 300.0, 2.0, healthy_conductor_available=False),
    ]

    print("=" * 72)
    print("AI-BASED UNDERGROUND CABLE FAULT LOCATOR — BENCH MODEL (<= 5V DC)")
    print("=" * 72)
    for sc in demos:
        meas = sim.simulate_measurement(sc)
        p_type, p_dist, p_status = estimate_fault_physics(meas)

        alpha = meas["alpha_murray"]
        row = dict(meas)
        row["alpha_murray_filled"] = -1.0 if np.isnan(alpha) else float(alpha)
        row["alpha_valid"] = 0.0 if np.isnan(alpha) else 1.0
        row["physics_dist_m"] = -1.0 if p_dist is None else float(p_dist)
        row["physics_valid"] = 0.0 if p_dist is None else 1.0

        X_cls = np.array([[row[c] for c in FEATURE_COLS]])
        X_hyb = np.array([[row[c] for c in FEATURE_COLS + ["physics_dist_m", "physics_valid"]]])

        pred_type = rf_cls.predict(X_cls)[0]
        if pred_type == "healthy":
            dist_str = "0.0 m (Healthy)"
        else:
            mean_d, std_d, oor = predict_with_uncertainty(rf_hyb, X_hyb)
            if oor[0]:
                dist_str = f"UNABLE TO LOCATE (uncertainty={std_d[0]:.1f} m)"
            else:
                dist_str = f"{mean_d[0]:.1f} m +/- {std_d[0]:.1f} m"

        print(
            f"True: {sc.fault_type:14s} @ {sc.distance_m:6.1f} m (Rf={sc.fault_resistance_ohm:5.0f} Ohm) "
            f"| Pred: {pred_type:14s} | {dist_str}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Run no-hardware simulation demo")
    args = parser.parse_args()
    run_demo()
