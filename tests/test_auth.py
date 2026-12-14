import pytest

from app import create_app, db
from app.models import User


class TestConfig:
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        u = User(username="analyst1", role="analyst")
        u.set_password("correct-horse")
        db.session.add(u)
        db.session.commit()
        yield app.test_client()
        db.drop_all()


def test_dashboard_requires_login(client):
    r = client.get("/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_login_success_and_failure(client):
    bad = client.post("/login", data={"username": "analyst1", "password": "nope"})
    assert b"incorrect" in bad.data
    ok = client.post("/login", data={"username": "analyst1", "password": "correct-horse"},
                     follow_redirects=True)
    assert b"Dashboard" in ok.data


def test_password_is_hashed(client):
    u = User.query.filter_by(username="analyst1").first()
    assert u.password_hash != "correct-horse"
