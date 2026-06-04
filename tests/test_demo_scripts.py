from urllib.error import URLError

import pytest


def test_demo_traffic_builds_realtime_prediction_urls(monkeypatch):
    from scripts import demo_traffic

    requested_urls = []

    def fake_get_json(url, timeout):
        requested_urls.append((url, timeout))
        return {"prediction": 0}

    monkeypatch.setattr(demo_traffic, "get_json", fake_get_json)

    results = demo_traffic.generate_demo_traffic(
        base_url="http://example.test",
        locations=[demo_traffic.Location("Test City", 1.25, 2.5)],
        timeout=3.0,
    )

    assert results == [{"location": "Test City", "prediction": 0}]
    assert requested_urls == [
        ("http://example.test/predict/realtime?latitude=1.25&longitude=2.5", 3.0)
    ]


def test_smoke_test_reports_named_check_failures(monkeypatch):
    from scripts import smoke_test

    def fake_get_json(_url, _timeout):
        raise URLError("offline")

    monkeypatch.setattr(smoke_test, "get_json", fake_get_json)

    results = smoke_test.run_smoke_tests(
        api_url="http://api.test",
        prometheus_url="http://prom.test",
        grafana_url="http://grafana.test",
        mlflow_url=None,
        timeout=0.1,
    )

    assert results[0].name == "api_health"
    assert results[0].ok is False
    assert "offline" in results[0].detail


def test_smoke_test_exit_code_is_nonzero_when_required_check_fails():
    from scripts import smoke_test

    results = [
        smoke_test.CheckResult("api_health", True, "ok", required=True),
        smoke_test.CheckResult("prometheus", False, "down", required=True),
        smoke_test.CheckResult("mlflow", False, "down", required=False),
    ]

    assert smoke_test.exit_code(results) == 1

