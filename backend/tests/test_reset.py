"""Forgot-password / reset flow. Email sending is patched so no real mail is sent."""
import app.routers.auth as authmod
from tests.test_auth import login, register


def test_forgot_password_is_quiet_for_unknown_email(client, monkeypatch):
    monkeypatch.setattr(authmod, "smtp_configured", lambda: True)
    monkeypatch.setattr(authmod, "send_reset_email", lambda to, code: None)
    # Never reveals whether the account exists.
    assert client.post("/auth/forgot-password", json={"email": "nobody@example.com"}).status_code == 204


def test_reset_password_end_to_end(client, monkeypatch):
    register(client)
    captured = {}
    monkeypatch.setattr(authmod, "smtp_configured", lambda: True)
    monkeypatch.setattr(authmod, "send_reset_email", lambda to, code: captured.update(code=code))

    assert client.post("/auth/forgot-password", json={"email": "student@example.com"}).status_code == 204
    assert "code" in captured

    # Wrong code is rejected.
    bad = client.post("/auth/reset-password",
                      json={"email": "student@example.com", "code": "000000", "new_password": "newpass123"})
    assert bad.status_code == 400

    # Correct code sets the new password.
    ok = client.post("/auth/reset-password",
                     json={"email": "student@example.com", "code": captured["code"], "new_password": "newpass123"})
    assert ok.status_code == 204

    # New password works, old one does not.
    assert login(client, password="newpass123").status_code == 200
    assert login(client, password="password123").status_code == 401


def test_reset_without_request_is_rejected(client):
    assert client.post("/auth/reset-password",
                       json={"email": "ghost@example.com", "code": "123456", "new_password": "newpass123"}).status_code == 400
