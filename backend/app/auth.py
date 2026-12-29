import hashlib
import hmac
import logging
import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google.auth.transport import requests
from google.oauth2 import id_token
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models import Center, User

logger = logging.getLogger(__name__)
PILOT_CENTER_ID = "horana-pilot"
DEMO_STAFF = (
    ("admin@horana.local", "AdminPass1", "Center Admin", "admin"),
    ("kasun@horana.local", "WorkerPass1", "Kasun", "worker"),
    ("nimal@horana.local", "WorkerPass1", "Nimal", "worker"),
    ("dinesh@horana.local", "WorkerPass1", "Dinesh", "worker"),
)
from app.schemas import (
    AuthInput,
    AuthResponse,
    AuthUser,
    GoogleAuthInput,
    ProvisionUserInput,
    RegisterInput,
)

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])
admin_router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
bearer = HTTPBearer(auto_error=False)

JWT_SECRET = os.getenv("JWT_SECRET_KEY", "development-only-change-this-secret")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000)
    return f"pbkdf2_sha256$200000${salt}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    if stored is None:
        return False
    try:
        algorithm, rounds, salt, expected = stored.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(rounds))
        return hmac.compare_digest(actual.hex(), expected)
    except (TypeError, ValueError):
        return False


def create_access_token(user: User) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user.id,
        "role": user.role,
        "center_id": user.center_id,
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def auth_user(user: User) -> AuthUser:
    return AuthUser(
        id=user.id, email=user.email, name=user.name,
        role=user.role, center_id=user.center_id,
    )


def auth_response(user: User) -> AuthResponse:
    return AuthResponse(access_token=create_access_token(user), user=auth_user(user))


def _demo_seed_enabled() -> bool:
    return os.getenv("SEED_DEMO_ACCOUNTS", "true").strip().lower() not in {"0", "false", "no"}


def _ensure_accounts() -> None:
    with SessionLocal() as db:
        if _demo_seed_enabled() and db.get(Center, PILOT_CENTER_ID) is not None:
            for email, password, name, role in DEMO_STAFF:
                if db.scalar(select(User).where(User.email == email)) is None:
                    db.add(User(
                        email=email, name=name, role=role, center_id=PILOT_CENTER_ID,
                        password_hash=hash_password(password),
                    ))
        email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
        if email and password:
            name = os.getenv("BOOTSTRAP_ADMIN_NAME", "Administrator").strip() or "Administrator"
            center_id = os.getenv("BOOTSTRAP_ADMIN_CENTER_ID", "").strip() or None
            if center_id and db.get(Center, center_id) is None:
                raise RuntimeError("BOOTSTRAP_ADMIN_CENTER_ID does not reference a center")
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    email=email, name=name, role="admin", center_id=center_id,
                    password_hash=hash_password(password),
                )
                db.add(user)
            else:
                user.name = name
                user.role = "admin"
                user.center_id = center_id
                user.password_hash = hash_password(password)
        db.commit()


def ensure_bootstrap_admin() -> None:
    try:
        _ensure_accounts()
    except SQLAlchemyError:
        logger.warning("Skipping account seed because the database is unavailable", exc_info=True)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload["sub"]
    except (jwt.PyJWTError, KeyError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_roles(*roles: Literal["customer", "worker", "admin"]):
    def dependency(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user

    return dependency


def require_center(user: User, center_id: str) -> None:
    if user.role != "admin" and user.center_id != center_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to this center")


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterInput, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        email=email, name=data.name.strip(), role="customer",
        password_hash=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return auth_response(user)


@router.post("/login", response_model=AuthResponse)
def login(data: AuthInput, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return auth_response(user)


@router.post("/google", response_model=AuthResponse)
def google_login(data: GoogleAuthInput, db: Session = Depends(get_db)):
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")
    try:
        claims = id_token.verify_oauth2_token(
            data.credential, requests.Request(), audience=GOOGLE_CLIENT_ID,
        )
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid Google credential") from exc

    google_sub = claims.get("sub")
    email = claims.get("email", "").strip().lower()
    name = claims.get("name", "").strip()
    if not google_sub or not email or claims.get("email_verified") is not True:
        raise HTTPException(status_code=401, detail="Google account email is not verified")

    user = db.scalar(select(User).where(
        (User.google_sub == google_sub) | (User.email == email),
    ))
    if user is None:
        user = User(email=email, name=name or email, role="customer", google_sub=google_sub)
        db.add(user)
    else:
        if user.google_sub is None:
            user.google_sub = google_sub
        if user.name == user.email and name:
            user.name = name
    db.commit()
    db.refresh(user)
    return auth_response(user)


@router.get("/me", response_model=AuthUser)
def me(user: Annotated[User, Depends(get_current_user)]):
    return auth_user(user)


@admin_router.get("/centers/{center_id}/users", response_model=list[AuthUser])
def list_center_users(
    center_id: str,
    user: Annotated[User, Depends(require_roles("admin"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    if db.get(Center, center_id) is None:
        raise HTTPException(status_code=404, detail="Center not found")
    return [
        auth_user(item)
        for item in db.scalars(select(User).where(
            User.center_id == center_id, User.role.in_(["worker", "admin"]),
        ).order_by(User.name))
    ]


@admin_router.post("/centers/{center_id}/users", response_model=AuthUser, status_code=status.HTTP_201_CREATED)
def provision_center_user(
    center_id: str,
    data: ProvisionUserInput,
    user: Annotated[User, Depends(require_roles("admin"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    if db.get(Center, center_id) is None:
        raise HTTPException(status_code=404, detail="Center not found")
    email = data.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    created = User(
        center_id=center_id, email=email, name=data.name.strip(),
        role=data.role, password_hash=hash_password(data.password),
    )
    db.add(created)
    db.commit()
    db.refresh(created)
    return auth_user(created)
