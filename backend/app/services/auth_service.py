"""Local authentication service using bcrypt password hashing and opaque DB sessions."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional

import bcrypt

from app.database.repositories import UserRepository
from app.exceptions import AuthenticationError, ConflictError
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


class AuthService:
    """Manages local single-user/multi-user registration, login, and session tokens."""

    def __init__(self, user_repo: UserRepository, session_hours: int = 24) -> None:
        self.repo = user_repo
        self.session_hours = session_hours

    def has_users(self) -> bool:
        return self.repo.count_users() > 0

    def _issue_session(self, user_row: dict) -> AuthResponse:
        raw_token = secrets.token_urlsafe(32)
        expires_at = (datetime.now() + timedelta(hours=self.session_hours)).replace(microsecond=0).isoformat()
        self.repo.create_session(int(user_row["id"]), _hash_token(raw_token), expires_at)
        return AuthResponse(
            access_token=raw_token,
            token_type="bearer",
            expires_at=expires_at,
            user=UserResponse(
                id=int(user_row["id"]),
                full_name=str(user_row["full_name"]),
                email=str(user_row["email"]),
                created_at=str(user_row["created_at"]),
            ),
        )

    def register(self, payload: RegisterRequest) -> AuthResponse:
        if self.repo.get_by_email(payload.email) is not None:
            raise ConflictError("An account with this email already exists.")
        pw_hash = _hash_password(payload.password)
        user_id = self.repo.create_user(payload.full_name, payload.email, pw_hash)
        user_row = self.repo.get_by_id(user_id)
        assert user_row is not None
        return self._issue_session(user_row)

    def login(self, payload: LoginRequest) -> AuthResponse:
        user_row = self.repo.get_by_email(payload.email)
        if user_row is None or not _verify_password(payload.password, str(user_row["password_hash"])):
            raise AuthenticationError("Invalid email or password.")
        return self._issue_session(user_row)

    def get_user_from_token(self, raw_token: str) -> UserResponse:
        if not raw_token or not raw_token.strip():
            raise AuthenticationError("Authentication token is missing.")
        row = self.repo.get_session_user(_hash_token(raw_token.strip()))
        if row is None:
            raise AuthenticationError("Session is invalid or has expired.")
        expires_at = datetime.fromisoformat(str(row["expires_at"]))
        if expires_at < datetime.now():
            self.repo.delete_session(_hash_token(raw_token.strip()))
            raise AuthenticationError("Session has expired. Please sign in again.")
        return UserResponse(
            id=int(row["id"]),
            full_name=str(row["full_name"]),
            email=str(row["email"]),
            created_at=str(row["created_at"]),
        )

    def logout(self, raw_token: Optional[str]) -> bool:
        if not raw_token:
            return False
        return self.repo.delete_session(_hash_token(raw_token.strip()))

    def change_email(self, user: UserResponse, email: str, current_password: str) -> UserResponse:
        row = self.repo.get_by_email(user.email)
        if row is None or not _verify_password(current_password, str(row["password_hash"])):
            raise AuthenticationError("Current password is incorrect.")
        existing = self.repo.get_by_email(email)
        if existing is not None and int(existing["id"]) != user.id:
            raise ConflictError("That email address is already in use.")
        self.repo.update_email(user.id, email)
        updated = self.repo.get_by_id(user.id)
        assert updated is not None
        return UserResponse.model_validate(updated)

    def change_password(self, user: UserResponse, current_password: str, new_password: str) -> None:
        row = self.repo.get_by_email(user.email)
        if row is None or not _verify_password(current_password, str(row["password_hash"])):
            raise AuthenticationError("Current password is incorrect.")
        self.repo.update_password_hash(user.id, _hash_password(new_password))
