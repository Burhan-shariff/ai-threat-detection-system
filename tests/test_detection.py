import os

from app import db
from app.models import Alert
from app.services.detection import run_detection, run_rules

from tests.test_ingestion import DATASETS, client  # noqa: F401  (logged-in client fixture)


def test_rules_thresholds():
    assert run_rules({"failed_logins": 0, "connections": 3, "bytes_sent": 500}) == []
    sev = {c: s for c, s, _ in run_rules({"failed_logins": 6})}
    assert sev["Possible brute force"] == "medium"
    sev = {c: s for c, s, _ in run_rules({"failed_logins": 12})}
    assert sev["Possible brute force"] == "high"
    hits = run_rules({"connections": 300, "bytes_sent": 1_500_000})
    assert {(c, s) for c, s, _ in hits} == {("Possible scan or flood", "high"),
                                            ("Unusual traffic volume", "medium")}


def test_reason_is_readable():
    _, _, reason = run_rules({"failed_logins": 9})[0]
    assert "9" in reason and "failed login" in reason


def test_detection_page_flow(client):
    with open(os.path.join(DATASETS, "sample_events.csv"), "rb") as f:
        client.post("/upload", data={"file": (f, "s.csv")}, content_type="multipart/form-data")
    r = client.post("/detect", follow_redirects=True)
    assert b"created" in r.data
    with client.application.app_context():
        first = Alert.query.count()
        assert first > 0
    client.post("/detect")  # running again must not duplicate alerts
    with client.application.app_context():
        assert Alert.query.count() == first
    assert client.get("/alerts?severity=high").status_code == 200


def test_alerts_requires_login():
    from app import create_app
    from tests.test_ingestion import TestConfig
    assert create_app(TestConfig).test_client().get("/alerts").status_code == 302
