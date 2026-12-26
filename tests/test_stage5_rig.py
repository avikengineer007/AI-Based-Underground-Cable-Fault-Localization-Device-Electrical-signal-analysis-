from rig.data_logger import log_simulated_rig


def test_stage5_rig_logger(tmp_path):
    out_csv = tmp_path / "rig_test.csv"
    df = log_simulated_rig(str(out_csv), n_samples=5)
    assert out_csv.exists()
    assert len(df) == 30
    assert (df["source"] == "simulated_rig").all()
    assert df["response_time_ms"].mean() < 50.0
