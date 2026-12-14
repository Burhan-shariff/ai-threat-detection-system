import os

import click
from app import create_app, db
from app.models import User

app = create_app()


@app.cli.command("init-db")
def init_db():
    """Create all tables."""
    db.create_all()
    print("Database initialised.")


def _clean(text):
    """Remove stray brackets/quotes/spaces that sneak in from pasting."""
    return text.strip().strip("[]'\"` ")


@app.cli.command("list-users")
def list_users():
    """Show stored usernames: flask --app run list-users"""
    for u in User.query.all():
        print(repr(u.username), u.role)
    print("(done)")


@app.cli.command("create-analyst")
@click.option("--username", prompt="Username")
@click.option("--password", prompt="Password (min 8 chars)", hide_input=True)
def create_analyst(username, password):
    """Create an analyst user: flask --app run create-analyst"""
    username = _clean(username)
    if not username:
        print("Username is empty.")
        return
    if len(password) < 8:
        print("Password too short.")
        return
    if User.query.filter_by(username=username).first():
        print("User already exists. Use reset-password instead.")
        return
    user = User(username=username, role="analyst")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    print(f"Analyst '{username}' created.")


@app.cli.command("reset-password")
@click.option("--username", prompt="Username")
@click.option("--password", prompt="New password (min 8 chars)", hide_input=True)
def reset_password(username, password):
    """Reset a password: flask --app run reset-password"""
    user = User.query.filter_by(username=_clean(username)).first()
    if not user:
        print("No such user. Run list-users to see stored names.")
        return
    if len(password) < 8:
        print("Password too short.")
        return
    user.set_password(password)
    db.session.commit()
    print(f"Password updated for '{user.username}'.")


if __name__ == "__main__":
    # Debug mode is off unless you set FLASK_DEBUG=1 (never leave it on when deployed).
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
