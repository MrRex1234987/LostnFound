"""Register, login and "who am I" endpoints (SRS FR-01 to FR-10).

LESSON 5 - A router groups related endpoints. The decorator says the HTTP method + URL:
    @router.post("/register")  ->  POST /auth/register
The function parameters tell FastAPI where each value comes from:
    data: UserCreate   -> JSON body
    form: ...Depends() -> form fields
    db: DbSession      -> injected dependency
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..config import settings
from ..deps import CurrentUser, DbSession
from ..models import AuditLog, Role, User
from ..ratelimit import login_limiter
from ..schemas import GoogleLogin, Token, UserCreate, UserOut
from ..security import create_access_token, hash_password, verify_password

# A password that can never match a real bcrypt check, used for Google-only accounts.
GOOGLE_ONLY_PLACEHOLDER = "google-oauth:no-password"

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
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
    try:
        db.commit()
    except IntegrityError:  # two people registering the same value at the same moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    db.refresh(user)
    return user  # response_model=UserOut strips everything except the safe fields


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
    db.add(AuditLog(actor_id=user.id, action="login", detail=user.email))
    db.commit()
    return Token(access_token=create_access_token(user.id, user.role.value))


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


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    """Needs a valid token. Returns the logged-in user."""
    return user
