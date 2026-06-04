from fastapi.testclient import TestClient

from api import app as api_app


client = TestClient(api_app.app)


def test_system_links_returns_local_service_urls():
    response = client.get("/system/links")

    assert response.status_code == 200
    payload = response.json()
    assert payload["api_docs"].endswith("/docs")
    assert payload["grafana"].startswith("http://")
    assert payload["prometheus"].startswith("http://")
    assert payload["mlflow"].startswith("http://")


def test_system_status_contains_model_database_and_links():
    response = client.get("/system/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["api"]["status"] == "ok"
    assert payload["model"]["exists"] is True
    assert "database" in payload
    assert "links" in payload


def test_drift_status_reports_expected_artifacts():
    response = client.get("/mlops/drift/status")

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) >= {
        "reference_data_exists",
        "current_data_exists",
        "drift_report_exists",
        "reference_rows",
        "current_rows",
    }


def test_demo_traffic_endpoint_uses_default_locations(monkeypatch):
    calls = []

    def fake_fetch(latitude, longitude):
        calls.append((latitude, longitude))
        return api_app.features_to_frame([1.0] * len(api_app.load_feature_names())), {
            "provider": "pytest",
            "latitude": latitude,
            "longitude": longitude,
        }

    monkeypatch.setattr(api_app, "fetch_realtime_weather_row", fake_fetch)
    monkeypatch.setattr(
        api_app,
        "predict_frame",
        lambda input_row, source, metadata=None: {
            "database_id": len(calls),
            "prediction": 0,
            "prediction_label": "no_precipitation_next_hour",
            "precipitation_probability": 0.1,
        },
    )

    response = client.post("/demo/traffic")

    assert response.status_code == 200
    payload = response.json()
    assert payload["generated"] >= 5
    assert len(payload["predictions"]) == payload["generated"]
    assert calls[0] == (40.7128, -74.006)

