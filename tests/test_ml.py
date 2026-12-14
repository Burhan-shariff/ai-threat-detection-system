import os

import pytest

from app import db
from app.models import Alert
from app.services import model as model_service
from app.services.detection import run_detection
from app.services.preprocessing import FEATURE_COLUMNS, build_features
from ml.generate_data import make_dataset
from ml.train import train

from tests.test_ingestion import DATASETS, client  # noqa: F401


def test_synthetic_data_shape_and_labels():
    df = make_dataset(n=1000, seed=1)
    assert len(df) == 1000
    assert set(df["label"].unique()) == {0, 1}
    assert 0.08 < df["label"].mean() < 0.16
    assert (df[["bytes_sent", "connections"]] > 0).all().all()


def test_build_features_columns():
    X = build_features(make_dataset(n=50, seed=1))
    assert list(X.columns) == FEATURE_COLUMNS


@pytest.fixture
def trained(tmp_path, monkeypatch):
    path = tmp_path / "model.joblib"
    result = train(n=2500, model_file=path, report_dir=tmp_path)
    monkeypatch.setattr(model_service, "MODEL_PATH", path)
    return result, tmp_path


def test_train_beats_rules_and_writes_report(trained):
    result, tmp = trained
    assert result["model"]["f1"] >= result["rules_only_baseline"]["f1"]
    assert (tmp / "ml_evaluation.md").exists()


def test_detection_stores_model_scores(client, trained):  # noqa: F811
    with open(os.path.join(DATASETS, "sample_events.csv"), "rb") as f:
        client.post("/upload", data={"file": (f, "s.csv")}, content_type="multipart/form-data")
    client.post("/detect")
    with client.application.app_context():
        alerts = Alert.query.all()
        assert alerts and all(a.model_score is not None for a in alerts)
    assert b"Model score" in client.get("/alerts").data


def test_detection_works_without_model(client, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setattr(model_service, "MODEL_PATH", tmp_path / "missing.joblib")
    with open(os.path.join(DATASETS, "sample_events.csv"), "rb") as f:
        client.post("/upload", data={"file": (f, "s.csv")}, content_type="multipart/form-data")
    with client.application.app_context():
        checked, created = run_detection()
        assert created > 0
        assert all(a.model_score is None for a in Alert.query.all())
    assert b"No model trained yet" in client.get("/alerts").data
