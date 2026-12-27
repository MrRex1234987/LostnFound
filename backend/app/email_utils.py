"""Sending the registration OTP by email.

Uses the standard-library smtplib (no extra dependency). Works with any SMTP provider; Gmail is
the easy default for a student project. See docs/EMAIL_OTP_SETUP.md.
"""
import secrets
import smtplib
import ssl
from email.message import EmailMessage

from .config import settings


def smtp_configured() -> bool:
    """True once the three SMTP essentials are set, which is what turns the OTP feature on."""
    return bool(settings.smtp_host and settings.smtp_user and settings.smtp_password)


def new_otp() -> str:
    """A 6-digit numeric code, zero-padded."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _send(to_email: str, subject: str, intro: str, code: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_from or settings.smtp_user}>"
    msg["To"] = to_email
    msg.set_content(
        f"{intro}\n\nYour code is: {code}\n\n"
        f"It expires in {settings.otp_ttl_minutes} minutes. If you did not request this, ignore this email."
    )
    msg.add_alternative(
        f"""<div style="font-family:system-ui,Arial,sans-serif;max-width:440px;margin:auto">
  <h2 style="margin:0 0 8px">Lost &amp; Found</h2>
  <p>{intro}</p>
  <p style="font-size:30px;font-weight:700;letter-spacing:6px;margin:16px 0">{code}</p>
  <p style="color:#666;font-size:13px">It expires in {settings.otp_ttl_minutes} minutes. If you didn't request this, you can ignore this email.</p>
</div>""",
        subtype="html",
    )
    context = ssl.create_default_context()
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
        server.starttls(context=context)
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)


def send_otp_email(to_email: str, code: str) -> None:
    """Registration verification code. Raises on failure so the caller can report it."""
    _send(to_email, "Your Lost & Found verification code",
          "Welcome! Use this code to finish creating your account:", code)


def send_reset_email(to_email: str, code: str) -> None:
    """Password-reset code. Raises on failure so the caller can report it."""
    _send(to_email, "Your Lost & Found password reset code",
          "Use this code to reset your password:", code)
