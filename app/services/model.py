"""Load the trained model and score events. Works without a model (returns None).

Only load model files you trained yourself: joblib files are pickles.
"""
from pathlib import Path

import joblib
import pandas as pd

from app.services.preprocessing import build_features

MODEL_PATH = Path(__file__).resolve().parents[2] / "ml" / "saved_model" / "model.joblib"
_cache = {"mtime": None, "model": None, "path": None}


def load_model():
    path = Path(MODEL_PATH)
    if not path.exists():
        return None
    mtime = path.stat().st_mtime
    if _cache["mtime"] != mtime or _cache["path"] != str(path):
        _cache.update(model=joblib.load(path), mtime=mtime, path=str(path))
    return _cache["model"]


def model_ready():
    return load_model() is not None


def score_events(rows):
    """rows: list of dicts with protocol, duration, bytes_sent, failed_logins, connections.

    Returns a list of model scores (0..1), or None if no model is trained.
    The score is the forest's vote share, NOT a calibrated probability.
    """
    model = load_model()
    if model is None or not rows:
        return None
    X = build_features(pd.DataFrame(rows))
    return [float(s) for s in model.predict_proba(X)[:, 1]]
