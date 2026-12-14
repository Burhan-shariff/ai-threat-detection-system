import csv
import io
import json
from datetime import datetime
from pathlib import Path

from flask import Blueprint, Response, render_template, request
from flask_login import login_required
from sqlalchemy import func

from app import db
from app.models import Alert, Event
from app.routes.alerts import SEVERITIES, STATUSES

reports_bp = Blueprint("reports", __name__)

EVAL_FILE = Path(__file__).resolve().parents[2] / "reports" / "ml_evaluation.json"
COLUMNS = ["alert_id", "event_time", "source", "destination", "protocol", "category",
           "severity", "status", "model_score", "reason", "analyst_note", "created_at"]


def safe_cell(value):
    """Stop spreadsheet formula injection: text starting with = + - @ is prefixed with '."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


@reports_bp.route("/alerts/export.csv")
@login_required
def export_csv():
    severity = request.args.get("severity", "")
    status = request.args.get("status", "")
    query = Alert.query.join(Event)
    if severity in SEVERITIES:
        query = query.filter(Alert.severity == severity)
    if status in STATUSES:
        query = query.filter(Alert.status == status)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(COLUMNS)
    for a in query.order_by(Alert.id).all():
        e = a.event
        row = [a.id, e.timestamp.strftime("%Y-%m-%d %H:%M:%S"), e.source, e.destination,
               e.protocol, a.category, a.severity, a.status,
               "" if a.model_score is None else f"{a.model_score:.3f}",
               a.reason, a.analyst_note or "", a.created_at.strftime("%Y-%m-%d %H:%M:%S")]
        writer.writerow([safe_cell(c) for c in row])

    name = f"alerts_{datetime.utcnow():%Y%m%d_%H%M}.csv"
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


def _counts(column):
    return dict(db.session.query(column, func.count(Alert.id)).group_by(column).all())


@reports_bp.route("/report")
@login_required
def report():
    top_sources = (db.session.query(Event.source, func.count(Alert.id))
                   .join(Alert, Alert.event_id == Event.id)
                   .group_by(Event.source).order_by(func.count(Alert.id).desc()).limit(5).all())
    top_alerts = (Alert.query.filter_by(severity="high")
                  .order_by(Alert.model_score.desc().nullslast(), Alert.id).limit(10).all())
    evaluation = None
    if EVAL_FILE.exists():
        try:
            evaluation = json.loads(EVAL_FILE.read_text())
        except ValueError:
            evaluation = None
    return render_template(
        "report.html", generated=datetime.utcnow(),
        total_events=Event.query.count(), total_alerts=Alert.query.count(),
        by_severity=_counts(Alert.severity), by_category=_counts(Alert.category),
        by_status=_counts(Alert.status), top_sources=top_sources,
        top_alerts=top_alerts, evaluation=evaluation)
