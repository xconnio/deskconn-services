from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from xconn._framework import async_ as xconn_async
from xconn._framework.async_ import register_async
from xconn._framework.helpers import import_app
from xconn.app import ExecutionMode
from xconn.types import Invocation

from deskconn.app import app
from deskconn.cli_login import uris
from deskconn.share import uris as share_uris
from deskconn.sign_in import uris as sign_in_uris
from tests.router import RegistrationSession

# What clients and the router's config depend on, spelled out: a procedure's callers' roles (none: anyone).
USER, SHARE_SITE, CLI, ROUTER = "user:cryptosign", "user:share", "xconnio:deskconn:app:cli", "xconn.iam"
PROCEDURES = {
    "com.deskconn.account.login.cli.start": [],
    "com.deskconn.account.login.cli.get": [USER],
    "com.deskconn.account.login.cli.approve": [USER],
    "com.deskconn.account.login.cli.deny": [USER],
    "com.deskconn.account.login.cli.poll": [],
    "com.deskconn.email.send": [ROUTER],
    "com.deskconn.share.create": [USER],
    "com.deskconn.share.list": [USER, SHARE_SITE],
    "com.deskconn.share.received": [USER, SHARE_SITE],
    "com.deskconn.share.revoke": [USER, SHARE_SITE],
    "com.deskconn.share.info": [USER, SHARE_SITE, CLI],
    "com.deskconn.share.verify": [ROUTER],
    "com.deskconn.share.authorize": [ROUTER],
    "com.deskconn.share.release": [ROUTER],
    "com.deskconn.share.sync": [ROUTER],
    "com.deskconn.share.signin.authorize": [USER],
    "com.deskconn.share.signin.redeem": [CLI],
}
TOPICS = {"io.xconn.iam.account.on_delete", "io.xconn.iam.resource.on_delete"}


@pytest.mark.asyncio
async def test_all_account_procedures_register_with_core():
    session = RegistrationSession()
    for uri, handler in app.procedures.items():
        await register_async(session, uri, handler)

    assert session.handlers.keys() == PROCEDURES.keys()
    assert {uri: handler.__xconn_allowed_roles__ for uri, handler in app.procedures.items()} == PROCEDURES


@pytest.mark.asyncio
async def test_the_schema_lists_every_procedure_and_topic(monkeypatch):
    session = RegistrationSession()
    session.subscribe = session.register
    monkeypatch.setattr(app, "set_session", lambda _: None)
    monkeypatch.setattr(
        xconn_async, "AsyncClient", lambda **_: SimpleNamespace(connect=AsyncMock(return_value=session))
    )
    await xconn_async._connect_async(app, xconn_async.ClientConfig(url="ws://127.0.0.1:1/ws", realm="com.deskconn"))

    schema = await session.handlers["com.deskconn.account.schema.get"](Invocation([], {}, {}))
    assert {doc["uri"]: doc["type"] for doc in schema.args} == {
        **dict.fromkeys(PROCEDURES, "procedure"),
        **dict.fromkeys(TOPICS, "topic"),
    }


def test_error_uris_are_the_ones_clients_know():
    assert uris.ERROR_PRINCIPAL_EXISTS == "io.xconn.error.principal_exists"
    assert uris.ERROR_CLI_LOGIN_NOT_FOUND == "io.xconn.error.cli_login_not_found"
    assert {name: uri for name, uri in vars(share_uris).items() if name.startswith("ERROR_")} == {
        "ERROR_USER_NOT_FOUND": "io.xconn.error.user_not_found",
        "ERROR_USER_NOT_VERIFIED": "io.xconn.error.user_not_verified",
        "ERROR_USER_NOT_AUTHORIZED": "io.xconn.error.user_not_authorized",
        "ERROR_DESKTOP_NOT_FOUND": "io.xconn.error.desktop_not_found",
        "ERROR_AUTHENTICATION_FAILED": "wamp.error.authentication_failed",
        "ERROR_INVALID_ARGUMENT": "wamp.error.invalid_argument",
        "ERROR_SHARE_LIMIT": "io.xconn.error.share_limit",
        "ERROR_SHARE_EXISTS": "io.xconn.error.share_exists",
        "ERROR_SHARE_NOT_FOUND": "io.xconn.error.share_not_found",
        "ERROR_SHARE_REVOKED": "io.xconn.error.share_revoked",
        "ERROR_SHARE_NOT_YET_AVAILABLE": "io.xconn.error.share_not_yet_available",
        "ERROR_SHARE_EXPIRED": "io.xconn.error.share_expired",
        "ERROR_SHARE_EXHAUSTED": "io.xconn.error.share_exhausted",
    }
    assert {name: uri for name, uri in vars(sign_in_uris).items() if name.startswith("ERROR_")} == {
        "ERROR_USER_NOT_FOUND": "io.xconn.error.user_not_found",
        "ERROR_USER_NOT_VERIFIED": "io.xconn.error.user_not_verified",
        "ERROR_SIGN_IN_INVALID": "io.xconn.error.share_sign_in_invalid",
    }


def test_service_launcher_uses_cryptosign(monkeypatch):
    from deskconn import __main__ as launcher

    monkeypatch.setenv("ROUTER_URL", "ws://127.0.0.1:1/ws")
    monkeypatch.setenv("DESKCONN_ACCOUNT_AUTHID", "test-account-service")
    monkeypatch.setenv("DESKCONN_ACCOUNT_PRIVATE_KEY", "01" * 32)
    captured = []
    monkeypatch.setattr(launcher, "connect", lambda app, config: captured.append((app, config)))
    launcher.run()

    target, config = captured[0]
    assert import_app(target) is app
    assert app.execution_mode == ExecutionMode.ASYNC
    assert config.url == "ws://127.0.0.1:1/ws"
    assert config.serializer == "msgpack"
    assert config.realm == "com.deskconn"
    assert config.authmethod == "cryptosign"
    assert config.authid == "test-account-service"
    assert config.private_key == "01" * 32
