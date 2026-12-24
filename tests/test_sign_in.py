from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from xconn.exception import ApplicationError

from deskconn import router
from deskconn.database.types import utcnow
from deskconn.sign_in import api
from deskconn.sign_in import helpers as sign_in_helpers
from deskconn.sign_in import uris as sign_in_uris
from tests.router import FakeRouter, raises

VERIFIER = "v" * 43
SIGNIN_EMAIL = "a@example.com"
AS_USER = {"caller_authid": SIGNIN_EMAIL, "caller_authrole": sign_in_helpers.ROLE_CRYPTOSIGN_USER}
AS_SHARE_SITE = {"caller_authid": "deskconn-cli", "caller_authrole": sign_in_helpers.ROLE_ANONYMOUS_CLI}


@pytest.fixture(autouse=True)
def fake_router(monkeypatch):
    global ROUTER
    ROUTER = FakeRouter()
    ROUTER.install(monkeypatch)


@pytest.fixture
def sign_ins(monkeypatch):
    """The sign-ins table, in memory; the router answers the key's grant."""
    table = {}

    async def create_sign_in(_, code_hash, challenge, email, expires_at, app):
        table[code_hash] = SimpleNamespace(challenge=challenge, email=email, expires_at=expires_at, app=app)

    async def take_sign_in(_, code_hash):
        return table.pop(code_hash, None)

    monkeypatch.setattr(api.sign_in_backend, "purge_sign_ins", AsyncMock())
    monkeypatch.setattr(api.sign_in_backend, "create_sign_in", create_sign_in)
    monkeypatch.setattr(api.sign_in_backend, "take_sign_in", take_sign_in)
    ROUTER.account(SIGNIN_EMAIL)
    ROUTER.granted = router.Key(
        email=SIGNIN_EMAIL, public_key="ab" * 32, expires_at=datetime(2027, 1, 1, tzinfo=timezone.utc), role=None
    )
    return table


def signin_authorize(call, challenge=None, details=AS_USER, app=None):
    kwargs = {"app": app} if app else None
    return call(
        "com.deskconn.share.signin.authorize", [challenge or sign_in_helpers.pkce_challenge(VERIFIER)], details, kwargs
    )


def signin_redeem(call, code, verifier=VERIFIER, details=AS_SHARE_SITE):
    return call("com.deskconn.share.signin.redeem", [code, verifier, "ab" * 32], details)


@pytest.mark.asyncio
async def test_sign_in_registers_the_key_with_the_verifier_once(call, sign_ins):
    code = (await signin_authorize(call)).args[0]["code"]
    # Only its hash is kept.
    assert list(sign_ins) == [sign_in_helpers.hash_code(code)]

    result = await signin_redeem(call, code)
    assert result.args[0] == {"authid": SIGNIN_EMAIL, "expires_at": "2027-01-01T00:00:00+00:00"}
    # A key of the share site's role, which may only look up shares.
    assert ROUTER.grants == [
        (SIGNIN_EMAIL, "ab" * 32, sign_in_helpers.SHARE_SITE_KEY_NAME, sign_in_helpers.ROLE_SHARE_SITE)
    ]
    await raises(sign_in_uris.ERROR_SIGN_IN_INVALID, signin_redeem(call, code))


@pytest.mark.parametrize(
    "app, name, role",
    [
        ("files", sign_in_helpers.FILES_SITE_KEY_NAME, sign_in_helpers.ROLE_FILES_SITE),
        ("shell", sign_in_helpers.SHELL_SITE_KEY_NAME, sign_in_helpers.ROLE_SHELL_SITE),
        ("review", sign_in_helpers.REVIEW_SITE_KEY_NAME, sign_in_helpers.ROLE_REVIEW_SITE),
    ],
)
@pytest.mark.asyncio
async def test_a_site_signing_in_gets_a_key_with_its_own_role(call, sign_ins, app, name, role):
    code = (await signin_authorize(call, app=app)).args[0]["code"]
    await signin_redeem(call, code)
    assert ROUTER.grants == [(SIGNIN_EMAIL, "ab" * 32, name, role)]
    await raises(sign_in_uris.ERROR_SIGN_IN_INVALID, signin_redeem(call, code))

    with pytest.raises(ApplicationError):
        await signin_authorize(call, app="elsewhere")


@pytest.mark.parametrize("app", ["share", "files", "shell", "review"])
@pytest.mark.asyncio
async def test_sign_in_refuses_a_wrong_verifier_and_an_expired_code(call, sign_ins, app):
    code = (await signin_authorize(call, app=app)).args[0]["code"]
    # A wrong verifier uses the code up.
    await raises(sign_in_uris.ERROR_SIGN_IN_INVALID, signin_redeem(call, code, verifier="w" * 43))
    await raises(sign_in_uris.ERROR_SIGN_IN_INVALID, signin_redeem(call, code))
    await raises(sign_in_uris.ERROR_SIGN_IN_INVALID, signin_redeem(call, "made-up"))

    code = (await signin_authorize(call, app=app)).args[0]["code"]
    sign_ins[sign_in_helpers.hash_code(code)].expires_at = utcnow()
    await raises(sign_in_uris.ERROR_SIGN_IN_INVALID, signin_redeem(call, code))
    assert ROUTER.grants == []


@pytest.mark.asyncio
async def test_sign_in_is_authorized_by_users_and_redeemed_by_the_share_site(call, sign_ins):
    with pytest.raises(ApplicationError):
        await signin_authorize(call, challenge="short")
    with pytest.raises(ApplicationError):
        await signin_authorize(call, details=AS_SHARE_SITE)
    code = (await signin_authorize(call)).args[0]["code"]
    with pytest.raises(ApplicationError):
        await signin_redeem(call, code, details=AS_USER)
    assert ROUTER.grants == []


@pytest.mark.asyncio
async def test_sign_in_with_a_key_that_never_expires(call, sign_ins):
    ROUTER.granted = router.Key(email=SIGNIN_EMAIL, public_key="ab" * 32, expires_at=None, role=None)
    code = (await signin_authorize(call)).args[0]["code"]
    assert (await signin_redeem(call, code)).args[0] == {"authid": SIGNIN_EMAIL, "expires_at": None}
