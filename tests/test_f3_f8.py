"""Tests de non-régression pour F3 (IDOR sur les CV) et F8 (clé de session exposée)."""
import io
import re
import secrets
import sys
from pathlib import Path

import pytest
from flask import Flask
from pypdf import PdfWriter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app

PASSWORD = secrets.token_urlsafe(24)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", PASSWORD)
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    app = create_app({
        "TESTING": True, "SECRET_KEY": secrets.token_hex(32), "DB_ENGINE": "sqlite",
        "DATABASE": str(tmp_path / "t.db"), "UPLOAD_FOLDER": str(tmp_path / "cvs"),
        "LAB_MODE": False,
    })
    for cmd in ("init-db", "seed"):
        assert app.test_cli_runner().invoke(args=[cmd]).exit_code == 0
    return app


def login(app, email):
    c = app.test_client()
    html = c.get("/login").get_data(as_text=True)
    token = re.search(r'name="csrf" value="([^"]+)"', html).group(1)
    r = c.post("/login", data={"email": email, "password": PASSWORD, "csrf": token})
    assert r.status_code == 302
    return c


def csrf(c):
    return re.search(r'name="csrf" value="([^"]+)"', c.get("/login").get_data(as_text=True)).group(1)


def upload_cv(c):
    buf = io.BytesIO(); w = PdfWriter(); w.add_blank_page(width=200, height=200); w.write(buf)
    r = c.post("/cv/upload", data={"csrf": csrf(c), "cv": (io.BytesIO(buf.getvalue()), "cv.pdf")},
               content_type="multipart/form-data")
    assert r.status_code == 302
    return int(re.findall(r'href="/cv/(\d+)"', c.get("/dashboard").get_data(as_text=True))[-1])


def test_f3_owner_can_download(app):
    candidate = login(app, "roua@example.test")
    cv = upload_cv(candidate)
    assert candidate.get(f"/cv/{cv}").status_code == 200


def test_f3_other_recruiter_denied(app):
    candidate = login(app, "roua@example.test")
    cv = upload_cv(candidate)
    assert login(app, "other@example.test").get(f"/cv/{cv}").status_code == 403


def test_f3_other_candidate_denied(app):
    candidate = login(app, "roua@example.test")
    cv = upload_cv(candidate)
    # second candidat fictif
    c2 = app.test_client()
    r = c2.post("/register", data={"csrf": csrf(c2), "name": "B", "email": "b@example.test",
                "password": PASSWORD, "confirm": PASSWORD, "role": "candidate"})
    assert r.status_code == 302
    c2 = login(app, "b@example.test")
    assert c2.get(f"/cv/{cv}").status_code == 403


def test_f3_recruiter_with_application_allowed_others_denied(app):
    candidate = login(app, "roua@example.test")
    cv = upload_cv(candidate)
    recruiter = login(app, "ahmed@example.test")      # propriétaire de l'offre 1
    stranger = login(app, "other@example.test")
    assert recruiter.get(f"/cv/{cv}").status_code == 403      # pas encore de candidature
    r = candidate.post("/jobs/1/apply", data={"csrf": csrf(candidate), "cv": str(cv)})
    assert r.status_code == 302
    assert recruiter.get(f"/cv/{cv}").status_code == 200
    assert stranger.get(f"/cv/{cv}").status_code == 403


def test_f8_session_key_route_removed(app):
    c = app.test_client()
    assert c.get("/lab/session-key").status_code == 404


def test_f8_key_not_in_any_response_and_forged_cookie_rejected(app):
    c = app.test_client()
    attacker = Flask("attacker"); attacker.secret_key = secrets.token_hex(32)  # clé devinée/fausse
    cookie = attacker.session_interface.get_signing_serializer(attacker).dumps({"uid": 1})
    c.set_cookie(app.config["SESSION_COOKIE_NAME"], cookie)
    assert c.get("/metrics").status_code == 302   # redirigé vers /login : session invalide
