from collections import Counter

from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func

from app import db
from app.models import Alert, Event

main_bp = Blueprint("main", __name__)


def _bucket_format(first, last):
    span = (last - first).total_seconds()
    if span <= 3 * 3600:
        return "%H:%M", 600          # 10-minute buckets
    if span <= 3 * 86400:
        return "%m-%d %H:00", 3600   # hourly
    return "%Y-%m-%d", 86400         # daily


def _timeline():
    times = [t for (t,) in db.session.query(Event.timestamp).order_by(Event.timestamp).all() if t]
    if not times:
        return {"labels": [], "events": [], "alerts": []}
    fmt, size = _bucket_format(times[0], times[-1])
    key = lambda t: int(t.timestamp() // size)  # noqa: E731
    ev = Counter(key(t) for t in times)
    al = Counter(key(t) for (t,) in db.session.query(Event.timestamp)
                 .join(Alert, Alert.event_id == Event.id).all() if t)
    from datetime import datetime
    keys = sorted(ev)
    return {"labels": [datetime.fromtimestamp(k * size).strftime(fmt) for k in keys],
            "events": [ev[k] for k in keys], "alerts": [al.get(k, 0) for k in keys]}


@main_bp.route("/")
@login_required
def dashboard():
    total_events = Event.query.count()
    total_alerts = Alert.query.count()
    by_severity = dict(
        db.session.query(Alert.severity, func.count(Alert.id)).group_by(Alert.severity).all()
    )
    by_category = dict(
        db.session.query(Alert.category, func.count(Alert.id)).group_by(Alert.category).all()
    )
    by_status = dict(
        db.session.query(Alert.status, func.count(Alert.id)).group_by(Alert.status).all()
    )
    recent = Alert.query.order_by(Alert.created_at.desc(), Alert.id.desc()).limit(10).all()
    return render_template(
        "dashboard.html",
        total_events=total_events,
        total_alerts=total_alerts,
        by_severity=by_severity,
        recent=recent,
        charts={"severity": by_severity, "category": by_category,
                "status": by_status, "timeline": _timeline()},
    )
