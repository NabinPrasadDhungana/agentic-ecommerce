import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.db import get_db_session
from app.models.sqlalchemy import User
from app.schemas.user_schemas import LoginRequest, UserCreate, UserResponse

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _get_secret_key() -> str:
    secret_key = os.getenv("SECRET_KEY", "").strip()
    if not secret_key:
        raise RuntimeError(
            "SECRET_KEY environment variable is required. "
            "Set it in backend/.env or the deployment environment."
        )
    return secret_key


SECRET_KEY = _get_secret_key()
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

db: Session = get_db_session()


def resolve_authenticated_user(authorization: str | None) -> User | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_uuid = payload.get("sub")
        if not user_uuid:
            return None
    except JWTError:
        return None

    session = get_db_session()
    try:
        return (
            session.query(User).filter(User.uuid == uuid.UUID(str(user_uuid))).first()
        )
    except Exception:
        return None
    finally:
        session.close()


def is_admin_user(user: User | None) -> bool:
    if not user:
        return False
    raw_admins = os.getenv("ADMIN_EMAILS", "")
    admin_emails = {e.strip().lower() for e in raw_admins.split(",") if e.strip()}

    if admin_emails:
        return user.email.lower() in admin_emails
    return "admin" in user.email.lower()


class UserServices:
    @staticmethod
    def register(user_data: UserCreate) -> UserResponse:
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise ValueError("Email already registered")

        user_obj = User(
            email=user_data.email,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            hashed_password=pwd_context.hash(user_data.password),
            salt=secrets.token_hex(16),
            is_active=True,
            email_verified=False,
        )
        db.add(user_obj)
        db.commit()
        db.refresh(user_obj)
        return UserResponse.model_validate(user_obj)

    @staticmethod
    def authenticate(login_request: LoginRequest) -> UserResponse | None:
        user = db.query(User).filter(User.email == login_request.email).first()
        if not user or not pwd_context.verify(
            login_request.password, user.hashed_password
        ):
            return None
        return UserResponse.model_validate(user)

    @staticmethod
    def create_access_token(user_id: str, expires_delta: timedelta) -> str:
        data: dict[str, Any] = {"sub": user_id}
        expire = datetime.now(UTC) + expires_delta
        data.update({"exp": expire})
        return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

    @staticmethod
    def get_current_user(token: str = Depends(oauth2_scheme)) -> UserResponse:
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_uuid = payload.get("sub")
            if user_uuid is None:
                raise HTTPException(status_code=401, detail="Invalid token")
        except JWTError:
            raise HTTPException(status_code=401, detail="Invalid token")

        user = db.query(User).filter(User.uuid == user_uuid).first()
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return UserResponse.model_validate(user)
