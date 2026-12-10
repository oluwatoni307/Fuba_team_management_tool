import hashlib
import secrets
import uuid

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from itsdangerous import BadSignature, URLSafeTimedSerializer

from .config import get_settings
from .policy import SESSION_DAYS

COOKIE = "tt_session"
_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def check_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def _signer(salt: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(get_settings().secret_key, salt=salt)


def make_session(user_id: uuid.UUID) -> str:
    return _signer("session").dumps(str(user_id))


def read_session(token: str | None) -> uuid.UUID | None:
    if not token:
        return None
    try:
        return uuid.UUID(_signer("session").loads(token, max_age=SESSION_DAYS * 86400))
    except (BadSignature, ValueError):
        return None


def new_invite_token() -> tuple[str, str]:
    """Return (token to share once, hash to store)."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def sign_blob(salt: str, data: dict) -> str:
    return _signer(salt).dumps(data)


def read_blob(salt: str, token: str, max_age: int) -> dict | None:
    try:
        return _signer(salt).loads(token, max_age=max_age)
    except BadSignature:
        return None
