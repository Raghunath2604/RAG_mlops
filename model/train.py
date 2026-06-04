import json
import os
import sys
from pathlib import Path

import joblib
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from data_sources.open_meteo import (
    DEFAULT_LOCATIONS,
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    build_labeled_weather_dataset,
    default_training_window,
    fetch_realtime_weather_rows,
)


MODEL_DIR = PROJECT_ROOT / "model"
DATA_DIR = PROJECT_ROOT / "data"
MODEL_PATH = MODEL_DIR / "model.pkl"
FEATURES_PATH = MODEL_DIR / "feature_names.json"
MODEL_INFO_PATH = MODEL_DIR / "model_info.json"
REFERENCE_PATH = DATA_DIR / "reference.csv"
CURRENT_PATH = DATA_DIR / "current.csv"


def _save_model(model: XGBClassifier) -> None:
    temp_path = MODEL_PATH.with_suffix(".tmp")
    joblib.dump(model, temp_path)
    temp_path.replace(MODEL_PATH)


def train() -> float:
    training_days = int(os.getenv("MLOPS_TRAINING_DAYS", "365"))
    start_date, end_date = default_training_window(training_days)
    data = build_labeled_weather_dataset(DEFAULT_LOCATIONS, start_date, end_date)

    X = data[FEATURE_COLUMNS]
    y = data[TARGET_COLUMN]

    if y.nunique() < 2:
        raise ValueError("Real weather data contained only one target class; choose a wider date range.")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    positive_count = int(y_train.sum())
    negative_count = int(len(y_train) - positive_count)
    scale_pos_weight = negative_count / max(positive_count, 1)

    model = XGBClassifier(
        eval_metric="logloss",
        random_state=42,
        n_estimators=250,
        max_depth=4,
        learning_rate=0.1,
        subsample=0.9,
        colsample_bytree=0.9,
        scale_pos_weight=scale_pos_weight,
    )
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    accuracy = accuracy_score(y_test, preds)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    _save_model(model)
    FEATURES_PATH.write_text(json.dumps(FEATURE_COLUMNS, indent=2), encoding="utf-8")
    MODEL_INFO_PATH.write_text(
        json.dumps(
            {
                "provider": "open-meteo",
                "target": TARGET_COLUMN,
                "target_definition": "1 when real historical precipitation in the next hour is greater than 0 mm",
                "training_start_date": start_date.isoformat(),
                "training_end_date": end_date.isoformat(),
                "training_rows": int(len(X)),
                "locations": [location.__dict__ for location in DEFAULT_LOCATIONS],
                "accuracy": accuracy,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    X_train.to_csv(REFERENCE_PATH, index=False)
    fetch_realtime_weather_rows(DEFAULT_LOCATIONS).to_csv(CURRENT_PATH, index=False)

    return accuracy


if __name__ == "__main__":
    acc = train()
    print(f"Model Accuracy: {acc:.4f}")
    print(f"Model saved successfully: {MODEL_PATH}")
    print(f"Reference data saved from real Open-Meteo history: {REFERENCE_PATH}")
    print(f"Current data initialized from live Open-Meteo forecasts: {CURRENT_PATH}")
