from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_PATH = PROJECT_ROOT / "data" / "reference.csv"
CURRENT_PATH = PROJECT_ROOT / "data" / "current.csv"
REPORT_PATH = PROJECT_ROOT / "monitoring" / "reports" / "drift_report.html"


def load_report_tools():
    try:
        from evidently.metric_preset import DataDriftPreset
        from evidently.report import Report

        return Report, DataDriftPreset
    except ImportError:
        from evidently import Report
        from evidently.presets import DataDriftPreset

        return Report, DataDriftPreset


def ensure_current_data(reference: pd.DataFrame) -> None:
    CURRENT_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not CURRENT_PATH.exists() or CURRENT_PATH.stat().st_size == 0:
        reference.sample(n=min(100, len(reference)), random_state=42).to_csv(
            CURRENT_PATH,
            index=False,
        )


def generate_drift_report() -> Path:
    if not REFERENCE_PATH.exists():
        raise FileNotFoundError(
            f"Reference data not found at {REFERENCE_PATH}. Run python model/train.py first."
        )

    reference = pd.read_csv(REFERENCE_PATH)
    ensure_current_data(reference)
    current = pd.read_csv(CURRENT_PATH)

    if list(reference.columns) != list(current.columns):
        raise ValueError("reference.csv and current.csv must contain the same columns.")

    Report, DataDriftPreset = load_report_tools()
    report = Report(metrics=[DataDriftPreset()])
    snapshot = report.run(reference_data=reference, current_data=current)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(snapshot, "save_html"):
        snapshot.save_html(str(REPORT_PATH))
    else:
        report.save_html(str(REPORT_PATH))
    return REPORT_PATH


if __name__ == "__main__":
    output = generate_drift_report()
    print(f"Drift report generated: {output}")
