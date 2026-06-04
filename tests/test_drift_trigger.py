import pandas as pd

from retraining import trigger


def test_check_drift_detects_large_mean_shift(tmp_path, monkeypatch):
    reference_path = tmp_path / "reference.csv"
    current_path = tmp_path / "current.csv"
    pd.DataFrame({"temperature_2m": [10.0, 11.0, 12.0]}).to_csv(reference_path, index=False)
    pd.DataFrame({"temperature_2m": [40.0, 41.0, 42.0]}).to_csv(current_path, index=False)

    monkeypatch.setattr(trigger, "REFERENCE_PATH", reference_path)
    monkeypatch.setattr(trigger, "CURRENT_PATH", current_path)

    drift_detected, score = trigger.check_drift()

    assert drift_detected is True
    assert score > trigger.DRIFT_THRESHOLD


def test_check_drift_rejects_mismatched_columns(tmp_path, monkeypatch):
    reference_path = tmp_path / "reference.csv"
    current_path = tmp_path / "current.csv"
    pd.DataFrame({"temperature_2m": [10.0]}).to_csv(reference_path, index=False)
    pd.DataFrame({"cloud_cover": [10.0]}).to_csv(current_path, index=False)

    monkeypatch.setattr(trigger, "REFERENCE_PATH", reference_path)
    monkeypatch.setattr(trigger, "CURRENT_PATH", current_path)

    try:
        trigger.check_drift()
    except ValueError as exc:
        assert "same columns" in str(exc)
    else:
        raise AssertionError("Expected mismatched columns to raise ValueError")

