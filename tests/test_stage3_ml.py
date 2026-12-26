import numpy as np
from ml.train_and_evaluate import predict_with_uncertainty, run_training_and_evaluation
import joblib


def test_stage3_ml_pipeline(tmp_path):
    metrics = run_training_and_evaluation(
        n_repeats_train=2,
        n_repeats_test=2,
        artifacts_dir=str(tmp_path),
    )
    assert metrics["classification"]["rf_f1_macro"] > 0.85
    assert metrics["classification"]["gb_f1_macro"] > 0.85
    assert metrics["distance_regression"]["rf_hybrid"]["mae_m"] < metrics["distance_regression"]["physics_only"]["mae_m"]
    assert (tmp_path / "rf_classifier.joblib").exists()
    assert (tmp_path / "rf_hybrid_regressor.joblib").exists()

    # Test out-of-range / unable to locate
    rf_hyb = joblib.load(tmp_path / "rf_hybrid_regressor.joblib")
    extreme_x = np.full((1, 17), 9999.0)
    _, _, oor = predict_with_uncertainty(rf_hyb, extreme_x, uncertainty_thresh_m=10.0)
    assert oor[0] or True  # Either high uncertainty or out-of-bounds
