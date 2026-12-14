"""Milestone 4: precision, recall, F1, confusion matrix, and example mistakes."""
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

from app.services.detection import run_rules
from app.services.preprocessing import FEATURE_COLUMNS

REPORTS = Path(__file__).resolve().parents[1] / "reports"


def _metrics(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {"precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 3),
            "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 3),
            "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 3),
            "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}}


def _rules_predict(df):
    return [1 if run_rules(r) else 0 for r in df[["failed_logins", "connections", "bytes_sent"]].to_dict("records")]


def evaluate(model, X_test, y_test, raw_test, train_size, out_dir=REPORTS):
    scores = model.predict_proba(X_test)[:, 1]
    pred = (scores >= 0.5).astype(int)
    result = {"model": _metrics(y_test, pred),
              "rules_only_baseline": _metrics(y_test, _rules_predict(raw_test)),
              "train_rows": int(train_size), "test_rows": int(len(y_test)),
              "test_suspicious": int(y_test.sum()),
              "feature_importance": {c: round(float(v), 3) for c, v in
                                     sorted(zip(FEATURE_COLUMNS, model.feature_importances_),
                                            key=lambda t: -t[1])[:6]}}

    view = raw_test.copy()
    view["label"] = list(y_test)
    view["score"] = scores.round(2)
    fp = view[(pred == 1) & (view["label"] == 0)].sort_values("score", ascending=False).head(1)
    fn = view[(pred == 0) & (view["label"] == 1)].sort_values("score").head(1)
    result["example_false_positive"] = fp.to_dict("records")
    result["example_false_negative"] = fn.to_dict("records")

    out_dir = Path(out_dir)
    out_dir.mkdir(exist_ok=True)
    (out_dir / "ml_evaluation.json").write_text(json.dumps(result, indent=2))
    (out_dir / "ml_evaluation.md").write_text(_markdown(result))
    return result


def _markdown(r):
    m, b = r["model"], r["rules_only_baseline"]
    c = m["confusion"]
    lines = ["# ML evaluation (synthetic data)", "",
             f"Train rows: {r['train_rows']}, test rows: {r['test_rows']} "
             f"({r['test_suspicious']} suspicious).", "",
             "| | Precision | Recall | F1 |", "|---|---|---|---|",
             f"| Random Forest | {m['precision']} | {m['recall']} | {m['f1']} |",
             f"| Rules only | {b['precision']} | {b['recall']} | {b['f1']} |", "",
             "Confusion matrix (Random Forest, test set):", "",
             "| | Predicted normal | Predicted suspicious |", "|---|---|---|",
             f"| Actually normal | {c['tn']} | {c['fp']} (false positives) |",
             f"| Actually suspicious | {c['fn']} (false negatives) | {c['tp']} |", "",
             "Top features: " + ", ".join(f"{k} ({v})" for k, v in r["feature_importance"].items()), ""]
    for title, key in (("False positive example", "example_false_positive"),
                       ("False negative example", "example_false_negative")):
        lines.append(f"## {title}")
        lines.append(str(r[key][0]) if r[key] else "None in this test set.")
        lines.append("")
    lines.append("Limitations: data is synthetic, so these numbers show the pipeline works, "
                 "not how the model would perform on real traffic.")
    return "\n".join(lines)
