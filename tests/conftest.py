import pytest


@pytest.fixture(autouse=True)
def _no_real_model(tmp_path, monkeypatch):
    """Tests must not depend on a model you trained locally."""
    from app.services import model as model_service
    monkeypatch.setattr(model_service, "MODEL_PATH", tmp_path / "no-model.joblib")
