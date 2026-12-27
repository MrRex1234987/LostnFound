"""Email-OTP registration flow. Email sending is patched so no real mail is sent."""
import app.routers.auth as authmod
from tests.test_auth import login, register


def test_registration_without_smtp_is_unchanged(client):
    # Default config has no SMTP, so registration stays a one-step flow.
    r = register(client)
    assert r.status_code == 201
    assert r.json()["otp_required"] is False
    assert login(client).status_code == 200


def test_otp_required_when_smtp_configured(client, monkeypatch):
    captured = {}
    monkeypatch.setattr(authmod, "smtp_configured", lambda: True)
    monkeypatch.setattr(authmod, "send_otp_email", lambda to, code: captured.update(to=to, code=code))

    r = register(client)
    assert r.status_code == 201 and r.json()["otp_required"] is True
    assert captured["to"] == "student@example.com"

    # Cannot log in until verified.
    assert login(client).status_code == 403

    # Wrong code is rejected.
    assert client.post("/auth/verify-otp", json={"email": "student@example.com", "code": "000000"}).status_code == 400

    # Correct code verifies and returns a token.
    ok = client.post("/auth/verify-otp", json={"email": "student@example.com", "code": captured["code"]})
    assert ok.status_code == 200 and "access_token" in ok.json()

    # And now the normal login works.
    assert login(client).status_code == 200


def test_resend_otp_is_quiet_for_unknown_email(client, monkeypatch):
    monkeypatch.setattr(authmod, "smtp_configured", lambda: True)
    monkeypatch.setattr(authmod, "send_otp_email", lambda to, code: None)
    # Never reveals whether the email exists.
    assert client.post("/auth/resend-otp", json={"email": "nobody@example.com"}).status_code == 204


def test_verify_without_pending_is_rejected(client):
    assert client.post("/auth/verify-otp", json={"email": "ghost@example.com", "code": "123456"}).status_code == 400
