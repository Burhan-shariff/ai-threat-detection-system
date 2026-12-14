"""Milestone 3: transparent rule checks.

Each rule looks at one event's numeric features and returns an alert
description (category, severity, readable reason) or None.
Thresholds live in RULES so they are easy to explain and tune.
Alerts are leads for a human analyst, not proof of an attack.
"""
import json

from app import db
from app.models import Alert, Event
from app.services.model import model_ready, score_events

# (feature, category, medium_at, high_at, label)
RULES = [
    ("failed_logins", "Possible brute force", 5, 10, "failed login attempts"),
    ("connections", "Possible scan or flood", 100, 250, "connections in one event"),
    ("bytes_sent", "Unusual traffic volume", 1_000_000, 2_000_000, "bytes sent"),
]


def run_rules(features):
    """Return a list of (category, severity, reason) for one event."""
    hits = []
    for feature, category, medium_at, high_at, label in RULES:
        value = features.get(feature, 0) or 0
        if value >= high_at:
            severity, threshold = "high", high_at
        elif value >= medium_at:
            severity, threshold = "medium", medium_at
        else:
            continue
        reason = f"{value:,} {label} (rule: {feature} >= {threshold:,})"
        hits.append((category, severity, reason))
    return hits


ML_THRESHOLD = 0.5


def _row(event, features):
    return {"protocol": event.protocol, **{k: features.get(k, 0) for k in
            ("duration", "bytes_sent", "failed_logins", "connections")}}


def _ml_severity(score):
    return "high" if score >= 0.85 else "medium" if score >= 0.65 else "low"


def run_detection():
    """Check events that have no alert yet, using the rules and (if trained) the model.

    - Rule hits become alerts with a readable reason; the model score is stored beside it.
    - If no rule matched but the model score is >= ML_THRESHOLD, an "ML anomaly" alert is made.
    - Existing alerts that have no model score yet are back-filled.
    Returns (events_checked, alerts_created).
    """
    already = {row[0] for row in db.session.query(Alert.event_id).distinct()}
    events = [e for e in Event.query.order_by(Event.id).all() if e.id not in already]
    feats = {e.id: json.loads(e.features_json or "{}") for e in events}
    scores = score_events([_row(e, feats[e.id]) for e in events])
    score_by_id = dict(zip([e.id for e in events], scores)) if scores else {}

    created = 0
    for event in events:
        score = score_by_id.get(event.id)
        hits = run_rules(feats[event.id])
        for category, severity, reason in hits:
            db.session.add(Alert(event_id=event.id, category=category, severity=severity,
                                 reason=reason, model_score=score, status="new"))
            created += 1
        if not hits and score is not None and score >= ML_THRESHOLD:
            db.session.add(Alert(
                event_id=event.id, category="ML anomaly", severity=_ml_severity(score),
                model_score=score, status="new",
                reason=f"Model score {score:.2f} (no rule matched; model score is not a probability)"))
            created += 1

    # back-fill scores on older alerts
    if model_ready():
        old = Alert.query.filter(Alert.model_score.is_(None)).all()
        if old:
            rows = [_row(a.event, json.loads(a.event.features_json or "{}")) for a in old]
            for alert, sc in zip(old, score_events(rows)):
                alert.model_score = sc
    db.session.commit()
    return len(events), created
