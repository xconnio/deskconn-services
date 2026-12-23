import os
import subprocess
import sys

import pytest
import resend
import xconn.framework

from deskconn.database.database import session_maker
from main import run
from tests.database import ROOT

SETTINGS = {
    "DESKCONN_DATABASE_URL": "sqlite+aiosqlite:///unused.db",
    "ROUTER_URL": "ws://127.0.0.1:1/ws",
    "DESKCONN_ACCOUNT_AUTHID": "test-account-service",
    "DESKCONN_ACCOUNT_PRIVATE_KEY": "01" * 32,
    "RESEND_API_KEY": "re_test",
}


def test_importing_needs_no_settings():
    env = {name: value for name, value in os.environ.items() if name not in {*SETTINGS, "X_DEBUG"}}
    # Nor does it read .env.
    code = f"import os, main, deskconn.email_templates; assert not {set(SETTINGS)} & os.environ.keys()"
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, check=True)


@pytest.fixture
def connected(monkeypatch):
    for name, value in SETTINGS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("X_DEBUG", "false")
    monkeypatch.setattr(resend, "api_key", None)
    session_maker.cache_clear()
    calls = []
    monkeypatch.setattr(xconn.framework, "connect", lambda *args: calls.append(args))
    return calls


@pytest.mark.parametrize("value", [None, ""])
@pytest.mark.parametrize("name", SETTINGS)
def test_the_service_does_not_start_without_a_setting(monkeypatch, connected, name, value):
    monkeypatch.delenv(name) if value is None else monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=name):
        run()
    assert not connected


def test_only_debug_mode_starts_without_an_email_key(monkeypatch, connected):
    run()
    assert resend.api_key == "re_test"

    monkeypatch.delenv("RESEND_API_KEY")
    monkeypatch.setenv("X_DEBUG", "true")
    run()
    assert len(connected) == 2
