"""Register, login and "who am I" endpoints (SRS FR-01 to FR-10).

LESSON 5 - A router groups related endpoints. The decorator says the HTTP method + URL:
    @router.post("/register")  ->  POST /auth/register
The function parameters tell FastAPI where each value comes from:
    data: UserCreate   -> JSON body
    form: ...Depends() -> form fields
    db: DbSession      -> injected dependency
"""
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..config import settings
from ..deps import CurrentUser, DbSession
from ..email_utils import new_otp, send_otp_email, send_reset_email, smtp_configured
from ..models import AuditLog, EmailVerification, PasswordReset, Role, User
from ..ratelimit import login_limiter
from ..schemas import (
    ForgotPassword, GoogleLogin, RegisterResult, ResendOtp, ResetPassword,
    Token, UserCreate, UserOut, VerifyOtp,
)
from ..security import create_access_token, hash_password, verify_password

# A password that can never match a real bcrypt check, used for Google-only accounts.
GOOGLE_ONLY_PLACEHOLDER = "google-oauth:no-password"

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_otp(db: DbSession, email: str) -> None:
    """Create or refresh the pending code for an email and send it. Caller commits."""
    code = new_otp()
    expires = datetime.utcnow() + timedelta(minutes=settings.otp_ttl_minutes)
    row = db.scalar(select(EmailVerification).where(EmailVerification.email == email))
    if row is None:
        row = EmailVerification(email=email, code=code, expires_at=expires, verified=False, attempts=0)
        db.add(row)
    else:
        row.code, row.expires_at, row.verified, row.attempts = code, expires, False, 0
    send_otp_email(email, code)  # raises on failure -> registration reports it


@router.post("/register", response_model=RegisterResult, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: DbSession):
    email = data.email.lower()
    exists = db.scalar(select(User).where(User.email == email))
    if exists:  # FR-02: reject a duplicate email
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")

    # The role is always "student" here. Never let a client choose its own role.
    user = User(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role=Role.student,
    )
    db.add(user)
    db.flush()  # sends the INSERT so user.id exists, but is not committed yet
    db.add(AuditLog(actor_id=user.id, action="register", detail=email))

    # When email is configured, require an OTP before this account can sign in.
    otp_required = smtp_configured()
    if otp_required:
        try:
            _issue_otp(db, email)
        except Exception:
            db.rollback()
            raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                                "We couldn't send the verification email. Please try again shortly.")
    try:
        db.commit()
    except IntegrityError:  # two people registering the same value at the same moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    db.refresh(user)
    result = RegisterResult.model_validate(user)
    result.otp_required = otp_required
    return result


@router.post("/login", response_model=Token)
def login(request: Request, form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    # OAuth2 forms always call the login field "username"; here it holds the email.
    email = form.username.strip().lower()
    # Brute-force guard: too many wrong passwords from one place for one account -> 429.
    key = f"{request.client.host if request.client else 'unknown'}|{email}"
    wait = login_limiter.blocked_for(key)
    if wait:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            "Too many failed sign-in attempts. Try again later.",
                            headers={"Retry-After": str(wait)})
    user = db.scalar(select(User).where(User.email == email))
    # Same error for "no such user" and "wrong password" so attackers learn nothing.
    if user is None or not user.is_active or not verify_password(form.password, user.password_hash):
        login_limiter.record_failure(key)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    login_limiter.reset(key)
    # If a code was sent at registration and not yet confirmed, block until it is.
    pending = db.scalar(select(EmailVerification).where(EmailVerification.email == email))
    if pending is not None and not pending.verified:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "Please verify your email first. Enter the code we sent you, or request a new one.")
    db.add(AuditLog(actor_id=user.id, action="login", detail=user.email))
    db.commit()
    return Token(access_token=create_access_token(user.id, user.role.value))


@router.post("/verify-otp", response_model=Token)
def verify_otp(data: VerifyOtp, db: DbSession):
    """Confirm the emailed code. On success the account is verified and the user is logged in."""
    email = data.email.lower()
    row = db.scalar(select(EmailVerification).where(EmailVerification.email == email))
    if row is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No pending verification for this email")
    if row.verified:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This email is already verified. Please sign in.")
    if row.attempts >= settings.otp_max_attempts:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Request a new code.")
    if datetime.utcnow() > row.expires_at:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This code has expired. Request a new one.")
    if data.code.strip() != row.code:
        row.attempts += 1
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incorrect code. Please try again.")

    row.verified = True
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Account not found")
    db.add(AuditLog(actor_id=user.id, action="verify_email", detail=email))
    db.commit()
    return Token(access_token=create_access_token(user.id, user.role.value))


@router.post("/resend-otp", status_code=status.HTTP_204_NO_CONTENT)
def resend_otp(data: ResendOtp, db: DbSession):
    """Send a fresh code. Always returns 204 so it never reveals whether the email exists."""
    email = data.email.lower()
    row = db.scalar(select(EmailVerification).where(EmailVerification.email == email))
    if row is not None and not row.verified and smtp_configured():
        try:
            _issue_otp(db, email)
            db.commit()
        except Exception:
            db.rollback()
    return None


@router.post("/google", response_model=Token)
def google_login(data: GoogleLogin, db: DbSession):
    """Sign in (or register) with a Google account.

    Google already verifies the user's email, so no separate verification mail is needed. The
    browser sends the ID token from Google Identity Services; we check it was really issued by
    Google for OUR client id, then find or create the matching account.
    """
    if not settings.google_client_id:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google sign-in is not configured on this server")
    try:
        from google.auth.transport import requests as google_requests
        from google.oauth2 import id_token
        info = id_token.verify_oauth2_token(data.credential, google_requests.Request(), settings.google_client_id)
    except ImportError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google sign-in is not available on this server")
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Could not verify your Google sign-in")

    if not info.get("email") or not info.get("email_verified"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Your Google account has no verified email")
    email = info["email"].lower()
    name = (info.get("name") or email.split("@")[0]).strip()[:120]

    user = db.scalar(select(User).where(User.email == email))
    if user is None:  # first Google sign-in creates a student account
        user = User(full_name=name, email=email, password_hash=GOOGLE_ONLY_PLACEHOLDER, role=Role.student)
        db.add(user)
        db.flush()
        db.add(AuditLog(actor_id=user.id, action="register_google", detail=email))
    elif not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is disabled")
    db.add(AuditLog(actor_id=user.id, action="login_google", detail=email))
    db.commit()
    return Token(access_token=create_access_token(user.id, user.role.value))


@router.post("/forgot-password", status_code=status.HTTP_204_NO_CONTENT)
def forgot_password(data: ForgotPassword, db: DbSession):
    """Email a reset code. Always returns 204 so it never reveals whether the email exists."""
    email = data.email.lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is not None and user.is_active and smtp_configured():
        code = new_otp()
        expires = datetime.utcnow() + timedelta(minutes=settings.otp_ttl_minutes)
        row = db.scalar(select(PasswordReset).where(PasswordReset.email == email))
        if row is None:
            row = PasswordReset(email=email, code=code, expires_at=expires, used=False, attempts=0)
            db.add(row)
        else:
            row.code, row.expires_at, row.used, row.attempts = code, expires, False, 0
        try:
            send_reset_email(email, code)
            db.add(AuditLog(actor_id=user.id, action="password_reset_requested", detail=email))
            db.commit()
        except Exception:
            db.rollback()
    return None


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(data: ResetPassword, db: DbSession):
    """Confirm the reset code and set a new password."""
    email = data.email.lower()
    row = db.scalar(select(PasswordReset).where(PasswordReset.email == email))
    if row is None or row.used:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No active reset request. Start again.")
    if row.attempts >= settings.otp_max_attempts:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Request a new code.")
    if datetime.utcnow() > row.expires_at:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This code has expired. Request a new one.")
    if data.code.strip() != row.code:
        row.attempts += 1
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incorrect code. Please try again.")

    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Account not found")
    user.password_hash = hash_password(data.new_password)
    row.used = True
    db.add(AuditLog(actor_id=user.id, action="password_reset", detail=email))
    db.commit()
    return None


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    """Needs a valid token. Returns the logged-in user."""
    return user
