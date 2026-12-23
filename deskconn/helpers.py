import base64
import secrets
import hashlib
from datetime import datetime, timezone, timedelta

import resend

from deskconn import config

EMAIL_FROM = "Deskconn <noreply@deskconn.com>"
# Aliases of the Resend templates defined in deskconn/email_templates.py
EMAIL_TEMPLATE_VERIFICATION_CODE = "deskconn-verification-code"
EMAIL_TEMPLATE_DESKTOP_INVITE = "deskconn-desktop-invite"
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


def send_user_verification_email(user_email: str, code: str) -> None:
    send_template_email(user_email, EMAIL_TEMPLATE_VERIFICATION_CODE, {"CODE": code})


def send_desktop_invite_email(inviter: str, invitee: str, desktop_name: str, role: str) -> None:
    send_template_email(
        invitee, EMAIL_TEMPLATE_DESKTOP_INVITE, {"INVITER": inviter, "DESKTOP_NAME": desktop_name, "ROLE": role}
    )


def send_template_email(to: str, template: str, variables: dict[str, str | int]) -> None:
    params: resend.Emails.SendParams = {
        "from": EMAIL_FROM,
        "to": [to],
        "template": {"id": template, "variables": variables},
    }

    send_email(params)


def send_email(params: resend.Emails.SendParams) -> None:
    if config.debug():
        print("-------------------------------------")
        print(f"[X_DEBUG] {params['template']['id']} email to {params['to']}: {params['template']['variables']}")
        print("-------------------------------------")
        return
    resend.Emails.send(params)
