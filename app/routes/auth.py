import time
from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, login_user, logout_user

from app import db
from app.models import AuditLog, User

auth_bp = Blueprint("auth", __name__)


def _is_safe_next(target):
    """Only allow same-site paths. Rejects //host and /\\host (browsers treat both as external)."""
    return (bool(target) and target.startswith("/") and not target.startswith("//")
            and "\\" not in target and not urlparse(target).netloc)


MAX_FAILS = 5
WINDOW_SECONDS = 300
_fails = {}  # (ip, username) -> list of failure times; in memory, resets on restart


def _recent_fails(key):
    now = time.time()
    _fails[key] = [t for t in _fails.get(key, []) if now - t < WINDOW_SECONDS]
    return len(_fails[key])


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        key = (request.remote_addr, username.lower())
        if _recent_fails(key) >= MAX_FAILS:
            flash("Too many failed attempts. Wait a few minutes and try again.", "error")
            return render_template("login.html"), 429
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            _fails.pop(key, None)
            login_user(user)
            db.session.add(AuditLog(user_id=user.id, action="login"))
            db.session.commit()
            nxt = request.args.get("next")
            return redirect(nxt if _is_safe_next(nxt) else url_for("main.dashboard"))
        _fails.setdefault(key, []).append(time.time())
        flash("Username or password is incorrect.", "error")
    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
