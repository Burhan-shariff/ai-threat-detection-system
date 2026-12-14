import os

from app import create_app
from app.models import Alert, AuditLog
from tests.test_ingestion import DATASETS, TestConfig, client  # noqa: F401


def _seed(client):
    with open(os.path.join(DATASETS, "sample_events.csv"), "rb") as f:
        client.post("/upload", data={"file": (f, "s.csv")}, content_type="multipart/form-data")
    client.post("/detect")
    with client.application.app_context():
        return Alert.query.first().id


def test_detail_page_shows_event_and_reason(client):  # noqa: F811
    aid = _seed(client)
    r = client.get(f"/alerts/{aid}")
    assert r.status_code == 200
    assert b"Why it was flagged" in r.data and b"Analyst review" in r.data
    assert client.get("/alerts/999999").status_code == 404


def test_status_and_note_saved_and_audited(client):  # noqa: F811
    aid = _seed(client)
    client.post(f"/alerts/{aid}/update", data={"status": "investigating", "note": "Checking logs"})
    with client.application.app_context():
        a = db_get(aid)
        assert a.status == "investigating" and a.analyst_note == "Checking logs"
        actions = [x.action for x in AuditLog.query.filter_by(alert_id=aid)]
        assert "status new -> investigating" in actions and "note updated" in actions
    assert b"Checking logs" in client.get(f"/alerts/{aid}").data
    assert b"status new -&gt; investigating" in client.get("/audit").data


def db_get(aid):
    from app import db
    return db.session.get(Alert, aid)


def test_invalid_status_and_long_note_rejected(client):  # noqa: F811
    aid = _seed(client)
    client.post(f"/alerts/{aid}/update", data={"status": "hacked"})
    client.post(f"/alerts/{aid}/update", data={"status": "resolved", "note": "x" * 1001})
    with client.application.app_context():
        assert db_get(aid).status == "new"
        assert AuditLog.query.filter_by(alert_id=aid).count() == 0


def test_unchanged_save_creates_no_audit_entry(client):  # noqa: F811
    aid = _seed(client)
    client.post(f"/alerts/{aid}/update", data={"status": "new", "note": ""})
    with client.application.app_context():
        assert AuditLog.query.filter_by(alert_id=aid).count() == 0


def test_dashboard_has_chart_data_and_requires_login(client):  # noqa: F811
    _seed(client)
    assert b'id="chart-data"' in client.get("/").data
    anon = create_app(TestConfig).test_client()
    for url in ("/audit", "/alerts/1"):
        assert anon.get(url).status_code == 302
    assert anon.post("/alerts/1/update", data={"status": "resolved"}).status_code == 302
