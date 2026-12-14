from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Sign in to continue."


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    login_manager.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    from app.routes.events import events_bp
    app.register_blueprint(events_bp)
    from app.routes.alerts import alerts_bp
    app.register_blueprint(alerts_bp)
    from app.routes.reports import reports_bp
    app.register_blueprint(reports_bp)

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; frame-ancestors 'none'; form-action 'self'")
        return resp

    if app.config.get("SECRET_KEY", "").startswith(("dev-only", "change-me")) and not app.testing:
        print("WARNING: SECRET_KEY is a placeholder. Put a random value in .env before sharing this app.")

    with app.app_context():
        from app import models  # noqa: F401
        db.create_all()

    return app
