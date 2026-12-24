from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

# base64url(sha256(verifier)), unpadded: a PKCE challenge.
Challenge = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{43}$")]
# An Ed25519 public key, hex.
PublicKeyHex = Annotated[str, StringConstraints(to_lower=True, pattern=r"^[0-9a-f]{64}$")]


class SignInAuthorize(BaseModel):
    challenge: Challenge
    # The site signing in: helpers.SIGN_IN_APPS.
    app: Literal["share", "files", "shell", "review"] = "share"


class SignInCode(BaseModel):
    """share.signin.authorize's answer: the code the web app sends back to the share site."""

    model_config = ConfigDict(from_attributes=True)

    code: str


class SignInRedeem(BaseModel):
    code: str
    verifier: Annotated[str, StringConstraints(min_length=43, max_length=128)]
    public_key: PublicKeyHex


class SignInRedeemed(BaseModel):
    """share.signin.redeem's answer: the share site's key is now the user's login, until expires_at."""

    model_config = ConfigDict(from_attributes=True)

    authid: str
    # None: never.
    expires_at: str | None
