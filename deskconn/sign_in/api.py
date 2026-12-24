import secrets
from typing import Annotated

from sqlalchemy.ext.asyncio import AsyncSession
from xconn import Component
from xconn.exception import ApplicationError
from xconn.types import CallDetails, Depends

from deskconn import router
from deskconn.database.session import get_database
from deskconn.database.types import utcnow
from deskconn.sign_in import backend as sign_in_backend
from deskconn.sign_in import helpers, schemas, uris

component = Component()


async def caller(details: CallDetails) -> router.Account:
    """The calling account, which must exist and be verified."""
    account = await router.account(component.session, details.authid) if details.authid else None
    if account is None:
        raise ApplicationError(uris.ERROR_USER_NOT_FOUND, f"User with authid '{details.authid}' not found")

    if not account.verified:
        raise ApplicationError(uris.ERROR_USER_NOT_VERIFIED, f"User with authid '{details.authid}' is not verified")
    return account


# The share site (share.deskconn.com), the files site (files.deskconn.com), the shell site
# (shell.deskconn.com) or the review site (review.deskconn.com), signing in through the web app, as
# OAuth's authorization code with PKCE (docs/sign-in.md): the web app, signed in, gets a code for the site's
# challenge and sends it back to the site, which redeems it with its verifier and the key to
# register. So a key reaches an account only from the browser tab that started the sign-in.
@component.register(
    "com.deskconn.share.signin.authorize",
    response_model=schemas.SignInCode,
    allowed_roles=[helpers.ROLE_CRYPTOSIGN_USER],
)
async def signin_authorize(
    rs: schemas.SignInAuthorize, details: CallDetails, db: Annotated[AsyncSession, Depends(get_database)]
):
    db_user = await caller(details)

    now = utcnow()
    # Codes nobody redeemed are deleted here.
    await sign_in_backend.purge_sign_ins(db, now)
    code = secrets.token_urlsafe(32)
    await sign_in_backend.create_sign_in(
        db, helpers.hash_code(code), rs.challenge, db_user.email, now + helpers.SIGN_IN_TTL, rs.app
    )

    return schemas.SignInCode(code=code)


@component.register(
    "com.deskconn.share.signin.redeem",
    response_model=schemas.SignInRedeemed,
    allowed_roles=[helpers.ROLE_ANONYMOUS_CLI],
)
async def signin_redeem(rs: schemas.SignInRedeem, db: Annotated[AsyncSession, Depends(get_database)]):
    # Taken before the verifier is checked: a wrong one uses the code up, so it can't be guessed at.
    db_sign_in = await sign_in_backend.take_sign_in(db, helpers.hash_code(rs.code))
    valid = db_sign_in is not None and db_sign_in.expires_at > utcnow()
    valid = valid and helpers.verifier_matches(rs.verifier, db_sign_in.challenge)
    db_user = await router.account(component.session, db_sign_in.email) if valid else None
    if db_user is None or not db_user.verified:
        raise ApplicationError(uris.ERROR_SIGN_IN_INVALID, "This sign-in has expired or was already used")

    # Each site's key has a role of its own, so it can only do what the site needs (the router's
    # config), not act for the account: look up shares, or work with the files or shells on its machines.
    name, role = helpers.SIGN_IN_APPS[db_sign_in.app]
    key = await router.grant(component.session, db_user.email, rs.public_key, name, role)
    expires_at = key.expires_at.isoformat() if key.expires_at else None

    return schemas.SignInRedeemed(authid=db_user.email, expires_at=expires_at)
