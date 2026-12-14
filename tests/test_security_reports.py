import csv
import io
import os

import pytest

from app import create_app, db
from app.models import Alert, Event, User
from app.routes import auth
from app.routes.reports import safe_cell
from tests.test_ingestion import DATASETS, TestConfig, client  # noqa: F401


@pytest.fixture(autouse=True)
def _reset_throttle():
    auth._fails.clear()


def _seed(client):  # noqa: F811
    with open(os.path.join(DATASETS, "sample_events.csv"), "rb") as f:
        client.post("/upload", data={"file": (f, "s.csv")}, content_type="multipart/form-data")
    client.post("/detect")


def test_export_csv_downloads_and_filters(client):  # noqa: F811
    _seed(client)
    r = client.get("/alerts/export.csv")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    assert "attachment" in r.headers["Content-Disposition"]
    rows = list(csv.DictReader(io.StringIO(r.data.decode())))
    assert len(rows) == 12 and "reason" in rows[0]
    high = list(csv.DictReader(io.StringIO(client.get("/alerts/export.csv?severity=high").data.decode())))
    assert high and all(x["severity"] == "high" for x in high) and len(high) < len(rows)


def test_csv_formula_injection_is_neutralised():
    assert safe_cell("=HYPERLINK(\"http://x\")") == "'=HYPERLINK(\"http://x\")"
    assert safe_cell("+1") == "'+1" and safe_cell("@cmd") == "'@cmd"
    assert safe_cell("10.0.0.1") == "10.0.0.1" and safe_cell(5) == 5


def test_export_and_report_need_login():
    anon = create_app(TestConfig).test_client()
    assert anon.get("/alerts/export.csv").status_code == 302
    assert anon.get("/report").status_code == 302


def test_report_page_renders(client):  # noqa: F811
    _seed(client)
    r = client.get("/report")
    assert r.status_code == 200 and b"Summary report" in r.data and b"Alerts by category" in r.data


def test_security_headers_present(client):  # noqa: F811
    h = client.get("/").headers
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in h["Content-Security-Policy"]


def test_open_redirect_blocked():
    for bad in ("//evil.com", "/\\evil.com", "https://evil.com", "", None):
        assert auth._is_safe_next(bad) is False
    assert auth._is_safe_next("/alerts?severity=high") is True


def test_login_lockout_after_repeated_failures():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        u = User(username="a1", role="analyst")
        u.set_password("correct-horse")
        db.session.add(u)
        db.session.commit()
    c = app.test_client()
    for _ in range(auth.MAX_FAILS):
        assert c.post("/login", data={"username": "a1", "password": "nope"}).status_code == 200
    r = c.post("/login", data={"username": "a1", "password": "correct-horse"})
    assert r.status_code == 429  # even the right password is refused while locked
