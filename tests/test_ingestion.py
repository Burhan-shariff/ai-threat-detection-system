import io
import os

import pytest

from app import create_app, db
from app.models import Event, User

DATASETS = os.path.join(os.path.dirname(os.path.dirname(__file__)), "datasets")


class TestConfig:
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    REQUIRED_COLUMNS = ["timestamp", "source", "destination", "protocol",
                        "duration", "bytes_sent", "failed_logins", "connections"]


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        u = User(username="analyst1", role="analyst")
        u.set_password("correct-horse")
        db.session.add(u)
        db.session.commit()
        c = app.test_client()
        c.post("/login", data={"username": "analyst1", "password": "correct-horse"})
        yield c
        db.drop_all()


def _upload(client, data, name="x.csv"):
    return client.post("/upload", data={"file": (io.BytesIO(data), name)},
                       content_type="multipart/form-data", follow_redirects=True)


def test_upload_requires_login():
    app = create_app(TestConfig)
    assert app.test_client().get("/upload").status_code == 302


def test_sample_file_imports_cleanly(client):
    with open(os.path.join(DATASETS, "sample_events.csv"), "rb") as f:
        r = _upload(client, f.read(), "sample_events.csv")
    assert b"Imported 200 events, rejected 0 rows" in r.data
    assert Event.query.count() == 200


def test_bad_rows_are_rejected_good_rows_kept(client):
    with open(os.path.join(DATASETS, "sample_events_with_errors.csv"), "rb") as f:
        r = _upload(client, f.read())
    assert b"Imported 5 events, rejected 4 rows" in r.data
    assert b"invalid timestamp" in r.data and b"negative" in r.data


def test_missing_columns_rejected(client):
    r = _upload(client, b"timestamp,source\n2026-01-01 00:00:00,a\n")
    assert b"Missing required columns" in r.data
    assert Event.query.count() == 0


def test_non_csv_rejected(client):
    r = _upload(client, b"hello", "evil.exe")
    assert b"Only .csv files" in r.data


def test_events_page_search(client):
    with open(os.path.join(DATASETS, "sample_events.csv"), "rb") as f:
        _upload(client, f.read())
    r = client.get("/events?q=10.0.0.99")
    assert r.status_code == 200 and b"10.0.0.99" in r.data
