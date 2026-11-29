import sys
import secrets
import sqlite3
import pytest
from pathlib import Path
from werkzeug.security import generate_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app

PASSWORD = "MotDePasseFictif-" + secrets.token_hex(8)


@pytest.fixture
def app(tmp_path):
    database = tmp_path / "test.db"

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": secrets.token_hex(32),
        "DB_ENGINE": "sqlite",
        "DATABASE": str(database),
        "UPLOAD_FOLDER": str(tmp_path / "cvs"),
        "LAB_MODE": False
    })

    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0

    with sqlite3.connect(database) as db:
        for uid, name, email in [
            (1, "Victime", "victime@example.test"),
            (2, "Autre", "autre@example.test"),
        ]:
            db.execute(
                "INSERT INTO users(id,name,email,password,role) VALUES(?,?,?,?,?)",
                (uid, name, email, generate_password_hash(PASSWORD), "candidate")
            )

    app.config["TEST_DATABASE"] = str(database)
    return app


def csrf_token(client):
    client.get("/login")
    with client.session_transaction() as session:
        return session["csrf"]


def login(client, email, password):
    return client.post(
        "/login",
        data={"email": email, "password": password, "csrf": csrf_token(client)}
    )


def profile_name(app, uid=1):
    with sqlite3.connect(app.config["TEST_DATABASE"]) as db:
        return db.execute("SELECT name FROM users WHERE id=?", (uid,)).fetchone()[0]


# ---------- F5 : CSRF sur /profile ----------

def test_f5_profile_without_token_rejected(app):
    client = app.test_client()
    assert login(client, "victime@example.test", PASSWORD).status_code == 302

    response = client.post(
        "/profile",
        data={"name": "PIRATE", "email": "victime@example.test"},
        headers={"Origin": "http://evil.example"}
    )
    assert response.status_code == 400
    assert profile_name(app) == "Victime"


def test_f5_profile_with_wrong_token_rejected(app):
    client = app.test_client()
    assert login(client, "victime@example.test", PASSWORD).status_code == 302

    response = client.post(
        "/profile",
        data={"name": "PIRATE", "email": "victime@example.test", "csrf": "faux"}
    )
    assert response.status_code == 400
    assert profile_name(app) == "Victime"


def test_f5_profile_with_valid_token_accepted(app):
    client = app.test_client()
    assert login(client, "victime@example.test", PASSWORD).status_code == 302

    client.get("/profile")
    with client.session_transaction() as session:
        token = session["csrf"]

    response = client.post(
        "/profile",
        data={"name": "Nouveau Nom", "email": "victime@example.test", "csrf": token}
    )
    assert response.status_code == 302
    assert profile_name(app) == "Nouveau Nom"


# ---------- F6 : limitation des tentatives de connexion ----------

def test_f6_correct_password_blocked_after_five_failures(app):
    client = app.test_client()
    for _ in range(5):
        assert login(client, "victime@example.test", "mauvais").status_code == 401

    response = login(client, "victime@example.test", PASSWORD)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_f6_login_works_below_threshold(app):
    client = app.test_client()
    for _ in range(4):
        assert login(client, "victime@example.test", "mauvais").status_code == 401

    assert login(client, "victime@example.test", PASSWORD).status_code == 302


def test_f6_success_resets_account_counter(app):
    client = app.test_client()
    for _ in range(4):
        assert login(client, "victime@example.test", "mauvais").status_code == 401
    assert login(client, "victime@example.test", PASSWORD).status_code == 302

    other = app.test_client()
    for _ in range(4):
        assert login(other, "victime@example.test", "mauvais").status_code == 401


def test_f6_lock_is_per_account(app):
    client = app.test_client()
    for _ in range(5):
        assert login(client, "victime@example.test", "mauvais").status_code == 401
    assert login(client, "victime@example.test", PASSWORD).status_code == 429

    assert login(client, "autre@example.test", PASSWORD).status_code == 302


def test_f6_password_spraying_blocked_per_ip(app):
    client = app.test_client()
    for i in range(20):
        assert login(client, f"inconnu{i}@example.test", "mauvais").status_code == 401

    assert login(client, "autre@example.test", PASSWORD).status_code == 429


def test_f6_block_is_logged(app):
    client = app.test_client()
    for _ in range(6):
        login(client, "victime@example.test", "mauvais")

    with sqlite3.connect(app.config["TEST_DATABASE"]) as db:
        count = db.execute(
            "SELECT count(*) FROM events WHERE event='login_blocked'"
        ).fetchone()[0]
    assert count == 1
