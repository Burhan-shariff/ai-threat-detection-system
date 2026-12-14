"""Milestone 4: train a Random Forest on synthetic data and save it.

Run from the project folder:  python -m ml.train
"""
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from app.services.preprocessing import build_features
from ml.evaluate import evaluate
from ml.generate_data import make_dataset

ROOT = Path(__file__).resolve().parents[1]
MODEL_FILE = ROOT / "ml" / "saved_model" / "model.joblib"


def train(n=6000, seed=42, model_file=MODEL_FILE, report_dir=None):
    df = make_dataset(n=n, seed=seed)
    X = build_features(df)
    y = df["label"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=seed)

    model = RandomForestClassifier(n_estimators=200, min_samples_leaf=2,
                                   class_weight="balanced", random_state=seed, n_jobs=-1)
    model.fit(X_tr, y_tr)

    raw_test = df.loc[X_te.index].drop(columns=["label"])
    kwargs = {"out_dir": report_dir} if report_dir else {}
    result = evaluate(model, X_te, y_te, raw_test, len(X_tr), **kwargs)

    Path(model_file).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_file)
    return result


if __name__ == "__main__":
    res = train()
    m, b = res["model"], res["rules_only_baseline"]
    print("Random Forest :", m["precision"], m["recall"], m["f1"], m["confusion"])
    print("Rules only    :", b["precision"], b["recall"], b["f1"], b["confusion"])
    print("Saved model to", MODEL_FILE)
    print("Report written to reports/ml_evaluation.md")
