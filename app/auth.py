"""Authentication utilities and FastAPI token authorization dependency."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import TOKEN_TTL_SECONDS
from app.database import get_db
from app.models import AuthToken, User
from app.repositories import TokenRepository, UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Return a SHA-256 hex digest for the given plaintext password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def authenticate_user(
    db: Session, username: str, password: str
) -> User | None:
    """Verify username and password and return the User if valid."""
    user_repo = UserRepository(db)
    user = user_repo.get_by_username(username)
    if user is None:
        return None
    if not secrets.compare_digest(user.password_hash, hash_password(password)):
        return None
    return user


def issue_token(db: Session, user: User) -> AuthToken:
    """Generate and persist a new expiring bearer token for the user."""
    token_value = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=TOKEN_TTL_SECONDS
    )
    token_repo = TokenRepository(db)
    return token_repo.create(
        user_id=user.id, token_value=token_value, expires_at=expires_at
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer token from Authorization header and return the User."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header.",
        )
    token_repo = TokenRepository(db)
    token_obj = token_repo.get_valid_token(credentials.credentials)
    if token_obj is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or has expired.",
        )
    return token_obj.user
