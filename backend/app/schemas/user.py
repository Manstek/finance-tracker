"""Pydantic-схемы пользователя (FR-1, FR-13)."""

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic import field_validator

from app.core.security import BCRYPT_PASSWORD_MAX_BYTES
from app.schemas.common import DatabaseText, Username, valid_text


class UserCreate(BaseModel):
    """Тело запроса регистрации."""

    username: Username = Field(
        min_length=3,
        max_length=50,
        pattern=r"^[A-Za-z0-9_-]+$",
        examples=["ivan"],
        description="Латиница, цифры, _ и -",
    )
    password: str = Field(
        min_length=8,
        max_length=BCRYPT_PASSWORD_MAX_BYTES,
        description="Не более 72 байт в UTF-8",
        examples=["12345678"],
    )
    email: DatabaseText | None = Field(default=None, max_length=255)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, username: str) -> str:
        # mode="before": обрезаем пробелы до проверки паттерна
        return username.strip() if isinstance(username, str) else username

    @field_validator("email")
    @classmethod
    def validate_email(cls, email: str | None) -> str | None:
        """Email опционален; если задан — проверяем формат (FR-12)."""
        if email is None:
            return None
        email = email.strip().lower()
        if not email:
            return None
        # Простая проверка без внешних зависимостей: local@domain.tld
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", email):
            raise ValueError("Укажите email в формате имя@домен.зона")
        return email

    @field_validator("password")
    @classmethod
    def validate_bcrypt_password(cls, password: str) -> str:
        valid_text(password)
        if len(password.encode("utf-8")) > BCRYPT_PASSWORD_MAX_BYTES:
            raise ValueError("Пароль должен занимать не более 72 байт в UTF-8")
        if "\0" in password:
            raise ValueError("Пароль не должен содержать нулевой символ")
        return password


class UserOut(BaseModel):
    """Данные пользователя в ответах API (без хеша пароля)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str | None = None
    is_admin: bool


class AdminUserOut(UserOut):
    """Профиль пользователя для администратора (FR-13) — с датой создания."""

    created_at: datetime


class ResetPasswordRequest(BaseModel):
    """Тело запроса сброса пароля администратором (UC-11)."""

    new_password: str = Field(
        min_length=8,
        max_length=BCRYPT_PASSWORD_MAX_BYTES,
        description="Не более 72 байт в UTF-8",
        examples=["87654321"],
    )

    @field_validator("new_password")
    @classmethod
    def validate_bcrypt_password(cls, password: str) -> str:
        valid_text(password)
        if len(password.encode("utf-8")) > BCRYPT_PASSWORD_MAX_BYTES:
            raise ValueError("Пароль должен занимать не более 72 байт в UTF-8")
        if "\0" in password:
            raise ValueError("Пароль не должен содержать нулевой символ")
        return password
