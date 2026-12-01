import secrets
import pytest
from app import create_app


@pytest.fixture
def app(tmp_path):
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": secrets.token_hex(32),
        "DB_ENGINE": "sqlite",
        "DATABASE": str(tmp_path / "test.db"),
        "UPLOAD_FOLDER": str(tmp_path / "cvs"),
        "LAB_MODE": False,
    })

    result = application.test_cli_runner().invoke(
        args=["init-db"]
    )
    assert result.exit_code == 0

    return application


def test_metrics_disabled(app, monkeypatch):
    monkeypatch.delenv("METRICS_TOKEN", raising=False)

    response = app.test_client().get("/internal/metrics")
    assert response.status_code == 404


def test_metrics_without_token(app, monkeypatch):
    monkeypatch.setenv("METRICS_TOKEN", secrets.token_hex(32))

    response = app.test_client().get("/internal/metrics")
    assert response.status_code == 401


def test_metrics_invalid_token(app, monkeypatch):
    monkeypatch.setenv("METRICS_TOKEN", secrets.token_hex(32))

    response = app.test_client().get(
        "/internal/metrics",
        headers={"Authorization": "Bearer " + secrets.token_hex(32)}
    )

    assert response.status_code == 401


def test_metrics_valid_token(app, monkeypatch):
    token = secrets.token_hex(32)
    monkeypatch.setenv("METRICS_TOKEN", token)

    response = app.test_client().get(
        "/internal/metrics",
        headers={"Authorization": "Bearer " + token}
    )

    assert response.status_code == 200
    assert b"jobboard_security_events_total" in response.data
    assert token.encode() not in response.data


def test_admin_metrics_remains_protected(app):
    response = app.test_client().get("/metrics")
    assert response.status_code in (302, 401, 403)
