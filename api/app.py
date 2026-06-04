import json
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Dict, List, Union

import joblib
import numpy as np
import pandas as pd
from fastapi import Body, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from api.database import (
    database_health,
    init_database,
    recent_predictions,
    save_prediction_event,
)
from api.logger import logger
from api.metrics import ERROR_COUNT, PREDICTION_COUNT, REQUEST_COUNT, REQUEST_LATENCY
from data_sources.open_meteo import fetch_realtime_weather_row
from data_sources.open_meteo import DEFAULT_LOCATIONS


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "model" / "model.pkl"
FEATURES_PATH = PROJECT_ROOT / "model" / "feature_names.json"
CURRENT_DATA_PATH = PROJECT_ROOT / "data" / "current.csv"
REFERENCE_DATA_PATH = PROJECT_ROOT / "data" / "reference.csv"
DRIFT_REPORT_PATH = PROJECT_ROOT / "monitoring" / "reports" / "drift_report.html"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_database()
    yield


app = FastAPI(title="Real-Time Weather MLOps API", version="2.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8080",
        "http://localhost:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_feature_names() -> List[str]:
    if not FEATURES_PATH.exists():
        raise FileNotFoundError(
            f"Feature names not found at {FEATURES_PATH}. Run python model/train.py first."
        )
    return json.loads(FEATURES_PATH.read_text(encoding="utf-8"))


def load_model():
    if not MODEL_PATH.exists() or MODEL_PATH.stat().st_size == 0:
        raise FileNotFoundError(
            f"Model not found at {MODEL_PATH}. Run python model/train.py first."
        )
    return joblib.load(MODEL_PATH)


def features_to_frame(features: Union[List[float], Dict[str, float]]) -> pd.DataFrame:
    feature_names = load_feature_names()

    if isinstance(features, dict):
        missing = [name for name in feature_names if name not in features]
        extra = [name for name in features if name not in feature_names]
        if missing or extra:
            raise ValueError(f"Feature mismatch. Missing={missing}; extra={extra}")
        return pd.DataFrame([[float(features[name]) for name in feature_names]], columns=feature_names)

    if len(features) != len(feature_names):
        raise ValueError(f"Expected {len(feature_names)} features, received {len(features)}.")

    numeric_features = np.asarray(features, dtype=float).reshape(1, -1)
    return pd.DataFrame(numeric_features, columns=feature_names)


def append_current_data(row: pd.DataFrame) -> None:
    CURRENT_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    write_header = not CURRENT_DATA_PATH.exists() or CURRENT_DATA_PATH.stat().st_size == 0
    row.to_csv(CURRENT_DATA_PATH, mode="a", header=write_header, index=False)


def service_links() -> dict:
    return {
        "api_docs": "http://127.0.0.1:8010/docs",
        "api_health": "http://127.0.0.1:8010/health",
        "grafana": "http://127.0.0.1:3005",
        "grafana_dashboard": "http://127.0.0.1:3005/d/mlops-weather-overview/mlops-weather-overview",
        "prometheus": "http://127.0.0.1:9095",
        "mlflow": "http://127.0.0.1:5005",
    }


def csv_row_count(path: Path) -> int:
    if not path.exists() or path.stat().st_size == 0:
        return 0
    return int(len(pd.read_csv(path)))


def predict_frame(
    input_row: pd.DataFrame,
    source: str,
    metadata: dict | None = None,
) -> dict:
    global model

    model = load_model()
    prediction = int(model.predict(input_row)[0])
    probability = None

    if hasattr(model, "predict_proba"):
        probability = float(model.predict_proba(input_row)[0][1])

    append_current_data(input_row)
    PREDICTION_COUNT.labels(prediction=str(prediction)).inc()
    database_id = save_prediction_event(
        features=input_row.iloc[0].to_dict(),
        prediction=prediction,
        precipitation_probability=probability,
        source=source,
        metadata=metadata,
    )

    return {
        "database_id": database_id,
        "prediction": prediction,
        "prediction_label": "precipitation_next_hour" if prediction == 1 else "no_precipitation_next_hour",
        "precipitation_probability": probability,
    }


model = None


@app.middleware("http")
async def collect_metrics(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)

    start_time = time.perf_counter()
    endpoint = request.url.path
    method = request.method
    REQUEST_COUNT.labels(method=method, endpoint=endpoint).inc()

    try:
        response = await call_next(request)
        if response.status_code >= 400:
            ERROR_COUNT.labels(method=method, endpoint=endpoint).inc()
        return response
    except Exception:
        ERROR_COUNT.labels(method=method, endpoint=endpoint).inc()
        raise
    finally:
        REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(
            time.perf_counter() - start_time
        )


@app.get("/")
def home():
    return {"message": "Real-time weather ML API is running"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_path": str(MODEL_PATH),
        "model_exists": MODEL_PATH.exists() and MODEL_PATH.stat().st_size > 0,
        "model_loaded": model is not None,
        "provider": "open-meteo",
        "database": database_health(),
    }


@app.get("/features")
def expected_features():
    return {"features": load_feature_names()}


@app.get("/system/links")
def system_links():
    return service_links()


@app.get("/system/status")
def system_status():
    db = database_health()
    return {
        "api": {
            "status": "ok",
            "version": app.version,
            "provider": "open-meteo",
        },
        "model": {
            "path": str(MODEL_PATH),
            "exists": MODEL_PATH.exists() and MODEL_PATH.stat().st_size > 0,
            "loaded": model is not None,
            "features": load_feature_names(),
        },
        "database": db,
        "mlops": drift_status(),
        "links": service_links(),
    }


@app.get("/mlops/drift/status")
def drift_status():
    return {
        "reference_data_exists": REFERENCE_DATA_PATH.exists(),
        "current_data_exists": CURRENT_DATA_PATH.exists(),
        "drift_report_exists": DRIFT_REPORT_PATH.exists(),
        "reference_rows": csv_row_count(REFERENCE_DATA_PATH),
        "current_rows": csv_row_count(CURRENT_DATA_PATH),
        "drift_report_path": str(DRIFT_REPORT_PATH),
    }


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/database/health")
def database_status():
    return database_health()


@app.get("/predictions/recent")
def get_recent_predictions(limit: int = Query(20, ge=1, le=100)):
    return {"predictions": recent_predictions(limit)}


@app.post("/demo/traffic")
def demo_traffic():
    predictions = []
    for location in DEFAULT_LOCATIONS:
        input_row, metadata = fetch_realtime_weather_row(location.latitude, location.longitude)
        input_row = input_row[load_feature_names()]
        result = predict_frame(
            input_row,
            source="open_meteo_demo_traffic",
            metadata={**metadata, "location_name": location.name},
        )
        predictions.append(
            {
                "location": location.name,
                **result,
                "source": metadata,
            }
        )

    return {
        "generated": len(predictions),
        "predictions": predictions,
    }


@app.post("/predict")
def predict(features: Union[List[float], Dict[str, float]] = Body(
    ...,
    examples=[
        {
            "latitude": 40.7128,
            "longitude": -74.0060,
            "temperature_2m": 18.1,
            "relative_humidity_2m": 75.0,
            "dew_point_2m": 13.7,
            "apparent_temperature": 17.8,
            "precipitation": 0.0,
            "rain": 0.0,
            "pressure_msl": 1014.2,
            "cloud_cover": 68.0,
            "wind_speed_10m": 12.3,
            "wind_direction_10m": 220.0,
        }
    ],
)):
    try:
        input_row = features_to_frame(features)
        result = predict_frame(input_row, source="caller_supplied_features")

        logger.info(
            json.dumps(
                {
                    "event": "prediction",
                    "source": "caller_supplied_features",
                    "features": features,
                    "database_id": result["database_id"],
                    "prediction": result["prediction"],
                    "precipitation_probability": result["precipitation_probability"],
                }
            )
        )

        return result
    except ValueError as exc:
        logger.error(json.dumps({"event": "validation_error", "error": str(exc)}))
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception(json.dumps({"event": "prediction_error", "error": str(exc)}))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/predict/realtime")
def predict_realtime(latitude: float = 40.7128, longitude: float = -74.0060):
    try:
        input_row, metadata = fetch_realtime_weather_row(latitude, longitude)
        input_row = input_row[load_feature_names()]

        result = predict_frame(
            input_row,
            source="open_meteo_realtime",
            metadata=metadata,
        )
        result["source"] = metadata

        logger.info(
            json.dumps(
                {
                    "event": "prediction",
                    "source": "open_meteo_realtime",
                    "metadata": metadata,
                    "features": input_row.iloc[0].to_dict(),
                    "database_id": result["database_id"],
                    "prediction": result["prediction"],
                    "precipitation_probability": result["precipitation_probability"],
                }
            )
        )

        return result
    except Exception as exc:
        logger.exception(json.dumps({"event": "realtime_prediction_error", "error": str(exc)}))
        raise HTTPException(status_code=500, detail=str(exc)) from exc
