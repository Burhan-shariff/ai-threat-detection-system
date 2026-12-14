import json

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app.models import Event
from app.services.ingestion import IngestionError, validate_and_load

events_bp = Blueprint("events", __name__)

PER_PAGE = 25


@events_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    result = None
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename:
            flash("Choose a CSV file first.", "error")
        else:
            try:
                result = validate_and_load(file)
                flash(f"Imported {result['accepted']} events, "
                      f"rejected {len(result['rejected'])} rows.", "ok")
            except IngestionError as exc:
                flash(str(exc), "error")
    return render_template("upload.html", result=result)


@events_bp.route("/events")
@login_required
def events():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    query = Event.query
    if q:
        like = f"%{q}%"
        query = query.filter(Event.source.like(like) | Event.destination.like(like)
                             | Event.protocol.like(like))
    pagination = query.order_by(Event.timestamp.desc()).paginate(
        page=page, per_page=PER_PAGE, error_out=False)
    rows = [(e, json.loads(e.features_json or "{}")) for e in pagination.items]
    return render_template("events.html", rows=rows, pagination=pagination, q=q)
