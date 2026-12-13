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

from ..deps import CurrentUser, DbSession
from ..models import AuditLog, Role, User
from ..ratelimit import login_limiter
from ..schemas import Token, UserCreate, UserOut
from ..security import create_access_token, hash_password, verify_password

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


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    """Needs a valid token. Returns the logged-in user."""
    return user
