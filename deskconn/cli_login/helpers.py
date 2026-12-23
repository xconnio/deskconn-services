import base64
import secrets
import hashlib
from datetime import datetime, timezone, timedelta

CLI_LOGIN_TTL_SECONDS = 600
CLI_LOGIN_POLL_INTERVAL_SECONDS = 3


def utcnow():
    return datetime.now(timezone.utc)


def cli_login_expires_at() -> datetime:
    return utcnow() + timedelta(seconds=CLI_LOGIN_TTL_SECONDS)


def generate_device_code() -> str:
    return secrets.token_urlsafe(32)


def hash_device_code(device_code: str) -> str:
    return hashlib.sha256(device_code.encode()).hexdigest()


def generate_user_code() -> str:
    # Base32 has no 0, 1, 8 or 9, so nothing in it reads like O, I or B when compared by eye.
    code = base64.b32encode(secrets.token_bytes(5)).decode()
    return f"{code[:4]}-{code[4:]}"


def normalize_user_code(user_code: str) -> str:
    code = user_code.strip().upper().replace("-", "")
    return f"{code[:4]}-{code[4:]}"
