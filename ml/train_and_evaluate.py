"""
ML Training & Evaluation Pipeline (Random Forest & Gradient Boosting).

Compares:
1. Physics-only
2. ML-only (RF & GB)
3. Hybrid (Physics + ML residual/feature)
Includes uncertainty estimation and 'unable to locate' out-of-range handling.
"""

import json
from pathlib import Path
from typing import Dict, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import confusion_matrix, f1_score, mean_absolute_error

from ml.dataset_generator import FEATURE_COLS, generate_train_test_datasets


def _distance_metrics(y_true: np.ndarray, y_pred: np.ndarray, total_len: float = 2000.0) -> Dict[str, float]:
    err = np.abs(y_true - y_pred)
    return {
        "mae_m": float(np.mean(err)),
        "mae_pct": float(np.mean(err) / total_len * 100.0),
        "max_err_m": float(np.max(err)),
        "max_err_pct": float(np.max(err) / total_len * 100.0),
    }


def predict_with_uncertainty(
    rf_reg: RandomForestRegressor,
    X: np.ndarray,
    uncertainty_thresh_m: float = 350.0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (mean_pred, std_uncertainty, unable_to_locate_mask)."""
    tree_preds = np.array([tree.predict(X) for tree in rf_reg.estimators_])
    mean_pred = np.mean(tree_preds, axis=0)
    std_pred = np.std(tree_preds, axis=0)
    out_of_range = (std_pred > uncertainty_thresh_m) | (mean_pred < -50.0) | (mean_pred > 2050.0)
    return mean_pred, std_pred, out_of_range


def run_training_and_evaluation(
    n_repeats_train: int = 4,
    n_repeats_test: int = 4,
    artifacts_dir: str = "ml/artifacts",
) -> Dict:
    out_dir = Path(artifacts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    train_df, test_df = generate_train_test_datasets(n_repeats_train, n_repeats_test)

    X_train = train_df[FEATURE_COLS].values
    y_cls_train = train_df["fault_type"].values
    X_test = test_df[FEATURE_COLS].values
    y_cls_test = test_df["fault_type"].values

    # 1. Classifiers
    rf_cls = RandomForestClassifier(n_estimators=100, random_state=42)
    gb_cls = GradientBoostingClassifier(n_estimators=100, random_state=42)
    rf_cls.fit(X_train, y_cls_train)
    gb_cls.fit(X_train, y_cls_train)

    rf_cls_pred = rf_cls.predict(X_test)
    gb_cls_pred = gb_cls.predict(X_test)
    phys_cls_pred = test_df["physics_type"].values

    # 2. Regressors (trained on faulty samples only)
    fault_train = train_df["fault_type"] != "healthy"
    fault_test = test_df["fault_type"] != "healthy"

    X_reg_train = train_df.loc[fault_train, FEATURE_COLS].values
    y_reg_train = train_df.loc[fault_train, "true_distance_m"].values
    X_reg_test = test_df.loc[fault_test, FEATURE_COLS].values
    y_reg_test = test_df.loc[fault_test, "true_distance_m"].values

    rf_reg = RandomForestRegressor(n_estimators=100, random_state=42)
    gb_reg = GradientBoostingRegressor(n_estimators=100, random_state=42)
    rf_reg.fit(X_reg_train, y_reg_train)
    gb_reg.fit(X_reg_train, y_reg_train)

    # 3. Hybrid Regressors (include physics_dist_m & physics_valid)
    hybrid_cols = FEATURE_COLS + ["physics_dist_m", "physics_valid"]
    X_hyb_train = train_df.loc[fault_train, hybrid_cols].values
    X_hyb_test = test_df.loc[fault_test, hybrid_cols].values

    rf_hyb = RandomForestRegressor(n_estimators=100, random_state=42)
    gb_hyb = GradientBoostingRegressor(n_estimators=100, random_state=42)
    rf_hyb.fit(X_hyb_train, y_reg_train)
    gb_hyb.fit(X_hyb_train, y_reg_train)

    # Evaluate Physics-only on valid physics predictions
    phys_valid_mask = test_df.loc[fault_test, "physics_valid"].values > 0.5
    phys_preds = test_df.loc[fault_test, "physics_dist_m"].values[phys_valid_mask]
    phys_true = y_reg_test[phys_valid_mask]

    rf_pred_mean, rf_pred_std, rf_oor = predict_with_uncertainty(rf_reg, X_reg_test)
    gb_pred = gb_reg.predict(X_reg_test)
    rf_hyb_mean, rf_hyb_std, rf_hyb_oor = predict_with_uncertainty(rf_hyb, X_hyb_test)
    gb_hyb_pred = gb_hyb.predict(X_hyb_test)

    metrics = {
        "classification": {
            "physics_f1_macro": float(f1_score(y_cls_test, phys_cls_pred, average="macro")),
            "rf_f1_macro": float(f1_score(y_cls_test, rf_cls_pred, average="macro")),
            "gb_f1_macro": float(f1_score(y_cls_test, gb_cls_pred, average="macro")),
            "rf_confusion_matrix": confusion_matrix(y_cls_test, rf_cls_pred).tolist(),
        },
        "distance_regression": {
            "physics_only": _distance_metrics(phys_true, phys_preds) if len(phys_true) > 0 else {},
            "physics_coverage": float(np.mean(phys_valid_mask)),
            "rf_ml_only": _distance_metrics(y_reg_test, rf_pred_mean),
            "gb_ml_only": _distance_metrics(y_reg_test, gb_pred),
            "rf_hybrid": _distance_metrics(y_reg_test, rf_hyb_mean),
            "gb_hybrid": _distance_metrics(y_reg_test, gb_hyb_pred),
            "rf_hybrid_mean_uncertainty_m": float(np.mean(rf_hyb_std)),
            "rf_hybrid_unable_to_locate_rate": float(np.mean(rf_hyb_oor)),
        },
    }

    joblib.dump(rf_cls, out_dir / "rf_classifier.joblib")
    joblib.dump(rf_hyb, out_dir / "rf_hybrid_regressor.joblib")
    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


if __name__ == "__main__":
    res = run_training_and_evaluation()
    print(json.dumps(res, indent=2))
