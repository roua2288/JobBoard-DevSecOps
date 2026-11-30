import io
import re
import secrets
import sqlite3
import pytest
from pypdf import PdfWriter
from app import create_app

PASSWORD = secrets.token_urlsafe(24)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", PASSWORD)
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": secrets.token_hex(32),
        "DB_ENGINE": "sqlite",
        "DATABASE": str(tmp_path / "test.db"),
        "UPLOAD_FOLDER": str(tmp_path / "cvs"),
        "LAB_MODE": False,
    })

    for cmd in ("init-db", "seed"):
        result = app.test_cli_runner().invoke(args=[cmd])
        assert result.exit_code == 0

    return app


def csrf(client):
    html = client.get("/login").get_data(as_text=True)
    return re.search(r'name="csrf" value="([^"]+)"', html).group(1)


def register(client, role, email):
    return client.post("/register", data={
        "csrf": csrf(client),
        "name": "Security Test",
        "email": email,
        "password": PASSWORD,
        "confirm": PASSWORD,
        "role": role,
    })


def login_candidate(app):
    client = app.test_client()
    response = client.post("/login", data={
        "csrf": csrf(client),
        "email": "roua@example.test",
        "password": PASSWORD,
    })

    assert response.status_code == 302
    return client


def upload(client, content, filename):
    return client.post("/cv/upload", data={
        "csrf": csrf(client),
        "cv": (io.BytesIO(content), filename),
    }, content_type="multipart/form-data")


def test_f4_admin_registration_rejected(app):
    client = app.test_client()
    response = register(client, "admin", "new-admin@example.test")
    assert response.status_code == 400

    with sqlite3.connect(app.config["DATABASE"]) as db:
        user = db.execute(
            "SELECT role FROM users WHERE email=?",
            ("new-admin@example.test",)
        ).fetchone()
        assert user is None


@pytest.mark.parametrize("role", ["candidate", "recruiter"])
def test_f4_valid_role_accepted(app, role):
    client = app.test_client()
    email = role + "-new@example.test"
    response = register(client, role, email)
    assert response.status_code == 302

    with sqlite3.connect(app.config["DATABASE"]) as db:
        user = db.execute(
            "SELECT role FROM users WHERE email=?", (email,)
        ).fetchone()
        assert user == (role,)


def test_f4_unknown_role_rejected(app):
    client = app.test_client()
    response = register(client, "unknown", "unknown@example.test")
    assert response.status_code == 400


def test_f7_fake_pdf_rejected(app):
    client = login_candidate(app)
    response = upload(client, b"Not a PDF document", "fake.pdf")
    assert response.status_code == 400


def test_f7_invalid_extension_rejected(app):
    client = login_candidate(app)
    response = upload(client, b"Test file", "test.txt")
    assert response.status_code == 400


def test_f7_valid_pdf_accepted(app):
    client = login_candidate(app)

    buffer = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(buffer)

    response = upload(client, buffer.getvalue(), "valid.pdf")
    assert response.status_code == 302
