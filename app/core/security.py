import base64
import hashlib
import hmac
import json
import secrets
import time

from app.config import settings


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt, settings.pbkdf2_iterations, dklen=32
    )
    return salt.hex() + "$" + digest.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt, settings.pbkdf2_iterations, dklen=32
        )
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def make_token(subject: str) -> str:
    payload = json.dumps(
        {"sub": subject, "exp": int(time.time()) + settings.token_ttl_hours * 3600}
    )
    b64 = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    sig = hmac.new(settings.secret_key.encode(), b64.encode(), hashlib.sha256).hexdigest()
    return b64 + "." + sig


def verify_token(token: str) -> str | None:
    try:
        b64, sig = token.rsplit(".", 1)
        expected = hmac.new(
            settings.secret_key.encode(), b64.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        padded = b64 + "=" * (-len(b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
        if payload["exp"] < time.time():
            return None
        return payload["sub"]
    except Exception:
        return None
