import base64
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

ROLE_CRYPTOSIGN_USER = "user:cryptosign"
# The anonymous login a site starts with, on com.deskconn.
ROLE_ANONYMOUS_CLI = "xconnio:deskconn:app:cli"

# How long a site has to redeem its sign-in code.
SIGN_IN_TTL = timedelta(minutes=2)
# What the share site's key is called among the account's keys.
SHARE_SITE_KEY_NAME = "Deskconn Share"
# The share site's key signs in with this role: it may only look up shares, and list
# and revoke the account's own (the router's config).
ROLE_SHARE_SITE = "user:share"
# What the files site's key is called among the account's keys.
FILES_SITE_KEY_NAME = "Deskconn Files"
# The files site's key signs in with this role: it may only work with the files on the account's
# machines (the router's config, and the machines' own check).
ROLE_FILES_SITE = "user:files"
# What the shell site's key is called among the account's keys.
SHELL_SITE_KEY_NAME = "Deskconn Shell"
# The shell site's key signs in with this role: it may only open shells on the account's machines
# (the router's config, and the machines' own check).
ROLE_SHELL_SITE = "user:shell"
# What the review site's key is called among the account's keys.
REVIEW_SITE_KEY_NAME = "Deskconn Review"
# The review site's key signs in with this role: it may only open and save files on the account's
# machines, and read their git changes (the router's config, and the machines' own check).
ROLE_REVIEW_SITE = "user:review"
# The sites that sign in through the web app, by the `app` a sign-in names: their key's name among
# the account's keys, and its role.
SIGN_IN_APPS: dict[str, tuple[str, str]] = {
    "share": (SHARE_SITE_KEY_NAME, ROLE_SHARE_SITE),
    "files": (FILES_SITE_KEY_NAME, ROLE_FILES_SITE),
    "shell": (SHELL_SITE_KEY_NAME, ROLE_SHELL_SITE),
    "review": (REVIEW_SITE_KEY_NAME, ROLE_REVIEW_SITE),
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_code(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def pkce_challenge(verifier: str) -> str:
    """base64url(sha256(verifier)), unpadded: what a site sends before signing in."""
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


def verifier_matches(verifier: str, challenge: str) -> bool:
    return hmac.compare_digest(pkce_challenge(verifier), challenge)
