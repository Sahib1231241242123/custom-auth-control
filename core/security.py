import hashlib
import secrets
from datetime import timedelta

from django.utils import timezone

PBKDF2_ALGORITHM = "sha256"
PBKDF2_ITERATIONS = 390000
TOKEN_TTL_DAYS = 7


def make_password_hash(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_{PBKDF2_ALGORITHM}${PBKDF2_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected_hash = password_hash.split("$", maxsplit=3)
    except ValueError:
        return False

    if not algorithm.startswith("pbkdf2_"):
        return False

    real_algorithm = algorithm.replace("pbkdf2_", "")
    digest = hashlib.pbkdf2_hmac(
        real_algorithm,
        password.encode("utf-8"),
        salt.encode("utf-8"),
        int(iterations),
    )
    return secrets.compare_digest(digest.hex(), expected_hash)


def generate_token_pair() -> tuple[str, str]:
    plain_token = f"atk_{secrets.token_urlsafe(32)}"
    token_hash = hashlib.sha256(plain_token.encode("utf-8")).hexdigest()
    return plain_token, token_hash


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def token_expiry() -> timezone.datetime:
    return timezone.now() + timedelta(days=TOKEN_TTL_DAYS)
