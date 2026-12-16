"""
Учетные записи: хеширование паролей и токены доступа.

Пароли хешируются библиотекой passlib (алгоритм bcrypt) — свой алгоритм
не пишем. В базе хранится только хеш, открытый пароль нигде не сохраняется.

Токен доступа — подписанная строка ``user_id.expires_at.signature``.
Подпись считается через HMAC-SHA256 на стандартной библиотеке, поэтому
не нужны дополнительные зависимости (JWT-библиотека).
"""

import base64
import hashlib
import hmac
import time

from passlib.context import CryptContext

from .config import SECRET_KEY, TOKEN_TTL_SECONDS

# bcrypt сам ограничивает длину пароля 72 байтами — обрезаем до входа,
# чтобы passlib не выдавал предупреждение на длинных паролях.
PASSWORD_HASH_MAX_BYTES = 72

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Возвращает хеш пароля для сохранения в БД."""
    prepared = password.encode("utf-8")[:PASSWORD_HASH_MAX_BYTES]
    return password_context.hash(prepared)


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяет пароль против сохранённого хеша."""
    prepared = password.encode("utf-8")[:PASSWORD_HASH_MAX_BYTES]
    try:
        return password_context.verify(prepared, password_hash)
    except ValueError:
        # Хеш в БД повреждён или создан несовместимым алгоритмом.
        return False


def _sign(payload: str) -> str:
    """Считает подпись HMAC-SHA256 для полезной нагрузки токена."""
    digest = hmac.new(SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def create_token(user_id: int) -> str:
    """Выдаёт токен доступа для пользователя."""
    expires_at = int(time.time()) + TOKEN_TTL_SECONDS
    payload = f"{user_id}.{expires_at}"
    return f"{payload}.{_sign(payload)}"


def read_token(token: str):
    """
    Проверяет токен и возвращает id пользователя.

    Возвращает None, если токен битый, просрочен или подпись не совпадает.
    """
    if not token:
        return None

    parts = token.split(".")
    if len(parts) != 3:
        return None

    user_id_text, expires_at_text, signature = parts
    payload = f"{user_id_text}.{expires_at_text}"

    # Сравнение через compare_digest защищает от атак по времени.
    if not hmac.compare_digest(_sign(payload), signature):
        return None

    try:
        expires_at = int(expires_at_text)
        user_id = int(user_id_text)
    except ValueError:
        return None

    if expires_at < int(time.time()):
        return None

    return user_id
