import pytest

from api import app as api_app


def test_features_to_frame_preserves_model_feature_order():
    features = {
        name: index + 0.5
        for index, name in enumerate(api_app.load_feature_names())
    }

    frame = api_app.features_to_frame(features)

    assert list(frame.columns) == api_app.load_feature_names()
    assert frame.iloc[0].tolist() == [index + 0.5 for index in range(len(features))]


def test_features_to_frame_rejects_missing_and_extra_fields():
    feature_names = api_app.load_feature_names()
    features = {name: 1.0 for name in feature_names}
    features.pop(feature_names[0])
    features["unexpected"] = 1.0

    with pytest.raises(ValueError) as error:
        api_app.features_to_frame(features)

    message = str(error.value)
    assert "Missing" in message
    assert feature_names[0] in message
    assert "unexpected" in message


def test_predict_frame_returns_database_id_and_probability(monkeypatch):
    class DummyModel:
        def predict(self, _frame):
            return [1]

        def predict_proba(self, _frame):
            return [[0.25, 0.75]]

    frame = api_app.features_to_frame([1.0] * len(api_app.load_feature_names()))

    monkeypatch.setattr(api_app, "load_model", lambda: DummyModel())
    monkeypatch.setattr(api_app, "append_current_data", lambda _row: None)
    monkeypatch.setattr(
        api_app,
        "save_prediction_event",
        lambda **_kwargs: 42,
    )

    result = api_app.predict_frame(frame, source="test")

    assert result == {
        "database_id": 42,
        "prediction": 1,
        "prediction_label": "precipitation_next_hour",
        "precipitation_probability": 0.75,
    }

