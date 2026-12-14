import json

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.models import Alert, AuditLog
from app.services.detection import run_detection
from app.services.model import model_ready

alerts_bp = Blueprint("alerts", __name__)

SEVERITIES = ("high", "medium", "low")
STATUSES = ("new", "investigating", "resolved")


@alerts_bp.route("/detect", methods=["POST"])
@login_required
def detect():
    checked, created = run_detection()
    flash(f"Checked {checked} new events, created {created} alerts.", "ok")
    return redirect(url_for("alerts.alerts"))


@alerts_bp.route("/alerts")
@login_required
def alerts():
    severity = request.args.get("severity", "")
    status = request.args.get("status", "")
    page = request.args.get("page", 1, type=int)
    query = Alert.query
    if severity in SEVERITIES:
        query = query.filter_by(severity=severity)
    if status in STATUSES:
        query = query.filter_by(status=status)
    pagination = query.order_by(Alert.created_at.desc(), Alert.id.desc()).paginate(
        page=page, per_page=25, error_out=False)
    return render_template("alerts.html", pagination=pagination, severity=severity,
                           status=status, severities=SEVERITIES, statuses=STATUSES,
                           model_ready=model_ready())


NOTE_LIMIT = 1000


@alerts_bp.route("/alerts/<int:alert_id>")
@login_required
def alert_detail(alert_id):
    alert = db.session.get(Alert, alert_id) or abort(404)
    features = json.loads(alert.event.features_json or "{}")
    history = (AuditLog.query.filter_by(alert_id=alert.id)
               .order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).all())
    return render_template("alert_detail.html", alert=alert, features=features,
                           history=history, statuses=STATUSES, note_limit=NOTE_LIMIT)


@alerts_bp.route("/alerts/<int:alert_id>/update", methods=["POST"])
@login_required
def alert_update(alert_id):
    alert = db.session.get(Alert, alert_id) or abort(404)
    status = request.form.get("status", alert.status)
    note = request.form.get("note", "").strip()
    if status not in STATUSES:
        flash("Invalid status.", "error")
        return redirect(url_for("alerts.alert_detail", alert_id=alert.id))
    if len(note) > NOTE_LIMIT:
        flash(f"Note is too long (max {NOTE_LIMIT} characters).", "error")
        return redirect(url_for("alerts.alert_detail", alert_id=alert.id))

    changes = []
    if status != alert.status:
        changes.append(f"status {alert.status} -> {status}")
        alert.status = status
    if note != (alert.analyst_note or ""):
        changes.append("note updated" if note else "note cleared")
        alert.analyst_note = note or None
    for action in changes:
        db.session.add(AuditLog(user_id=current_user.id, alert_id=alert.id, action=action))
    db.session.commit()
    flash("Saved." if changes else "No changes.", "ok")
    return redirect(url_for("alerts.alert_detail", alert_id=alert.id))


@alerts_bp.route("/audit")
@login_required
def audit():
    rows = (AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .limit(100).all())
    from app.models import User
    names = {u.id: u.username for u in User.query.all()}
    return render_template("audit.html", rows=rows, names=names)
