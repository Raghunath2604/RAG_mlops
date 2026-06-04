import subprocess
import sys
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_PATH = PROJECT_ROOT / "data" / "reference.csv"
CURRENT_PATH = PROJECT_ROOT / "data" / "current.csv"
DRIFT_THRESHOLD = 0.5


def check_drift() -> tuple[bool, float]:
    if not REFERENCE_PATH.exists():
        raise FileNotFoundError(
            f"Reference data not found at {REFERENCE_PATH}. Run python model/train.py first."
        )
    if not CURRENT_PATH.exists():
        raise FileNotFoundError(
            f"Current data not found at {CURRENT_PATH}. Call /predict/realtime first."
        )

    reference = pd.read_csv(REFERENCE_PATH)
    current = pd.read_csv(CURRENT_PATH)

    if list(reference.columns) != list(current.columns):
        raise ValueError("reference.csv and current.csv must contain the same columns.")

    reference_mean = reference.mean(numeric_only=True)
    current_mean = current.mean(numeric_only=True)
    reference_std = reference.std(numeric_only=True).replace(0, 1)
    drift_score = (abs(reference_mean - current_mean) / reference_std).max()
    return bool(drift_score > DRIFT_THRESHOLD), float(drift_score)


if __name__ == "__main__":
    drift_detected, score = check_drift()
    print(f"Drift score: {score:.4f}", flush=True)

    if drift_detected:
        print("Drift detected! Retraining...", flush=True)
        subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "retraining" / "retrain.py")],
            check=True,
            cwd=PROJECT_ROOT,
        )
    else:
        print("No significant drift")
