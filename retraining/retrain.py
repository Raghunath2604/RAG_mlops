import json
import os
import sys
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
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
)


CURRENT_PATH = PROJECT_ROOT / "data" / "current.csv"
MODEL_PATH = PROJECT_ROOT / "model" / "model.pkl"
FEATURES_PATH = PROJECT_ROOT / "model" / "feature_names.json"
MODEL_INFO_PATH = PROJECT_ROOT / "model" / "model_info.json"
REFERENCE_PATH = PROJECT_ROOT / "data" / "reference.csv"
MLRUNS_PATH = PROJECT_ROOT / "mlruns"
MLFLOW_DB_PATH = MLRUNS_PATH / "mlflow.db"
MLFLOW_ARTIFACT_ROOT = MLRUNS_PATH / "artifacts"


def _save_model(model: XGBClassifier) -> None:
    temp_path = MODEL_PATH.with_suffix(".tmp")
    joblib.dump(model, temp_path)
    temp_path.replace(MODEL_PATH)


def retrain() -> float:
    if not CURRENT_PATH.exists():
        raise FileNotFoundError(
            f"Current data not found at {CURRENT_PATH}. Call /predict/realtime first."
        )

    training_days = int(os.getenv("MLOPS_RETRAINING_DAYS", "60"))
    start_date, end_date = default_training_window(training_days)
    data = build_labeled_weather_dataset(DEFAULT_LOCATIONS, start_date, end_date)

    X = data[FEATURE_COLUMNS]
    y = data[TARGET_COLUMN]

    if y.nunique() < 2:
        raise ValueError("Real retraining data contained only one target class.")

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
    accuracy = accuracy_score(y_test, model.predict(X_test))

    MLRUNS_PATH.mkdir(parents=True, exist_ok=True)
    MLFLOW_ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)

    mlflow.set_tracking_uri(f"sqlite:///{MLFLOW_DB_PATH.as_posix()}")
    mlflow.set_experiment("mlops-retraining")

    with mlflow.start_run():
        mlflow.log_param("model_type", "xgboost")
        mlflow.log_param("data_provider", "open-meteo")
        mlflow.log_param("target", TARGET_COLUMN)
        mlflow.log_param("training_rows", len(X_train))
        mlflow.log_param("training_start_date", start_date.isoformat())
        mlflow.log_param("training_end_date", end_date.isoformat())
        mlflow.log_metric("accuracy", accuracy)
        mlflow.sklearn.log_model(model, name="model")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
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
                "accuracy": accuracy,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    X_train.to_csv(REFERENCE_PATH, index=False)
    return accuracy


if __name__ == "__main__":
    acc = retrain()
    print(f"New real-data model trained and saved: {MODEL_PATH}")
    print(f"Retrained model accuracy: {acc:.4f}")
