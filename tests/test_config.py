import os
import subprocess
import sys

import pytest
import resend

from deskconn import __main__ as launcher
from deskconn.database.session import session_maker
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
    code = f"""
import os, deskconn.__main__, deskconn.app, deskconn.email.templates
assert not {set(SETTINGS)} & os.environ.keys()
"""
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, check=True)


def test_the_installed_package_starts_from_any_directory(tmp_path):
    code = """
import runpy
import xconn.framework
from xconn._framework.helpers import import_app
xconn.framework.connect = lambda target, _: print("connected", len(import_app(target).procedures))
runpy.run_module("deskconn", run_name="__main__")
"""
    env = {**os.environ, **SETTINGS}
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, check=True, capture_output=True)
    assert result.stdout.split() == [b"connected", b"17"]


@pytest.fixture
def connected(monkeypatch):
    for name, value in SETTINGS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("X_DEBUG", "false")
    monkeypatch.setattr(resend, "api_key", None)
    session_maker.cache_clear()
    calls = []
    monkeypatch.setattr(launcher, "connect", lambda *args: calls.append(args))
    return calls


@pytest.mark.parametrize("value", [None, ""])
@pytest.mark.parametrize("name", SETTINGS)
def test_the_service_does_not_start_without_a_setting(monkeypatch, connected, name, value):
    monkeypatch.delenv(name) if value is None else monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=name):
        launcher.run()
    assert not connected


def test_only_debug_mode_starts_without_an_email_key(monkeypatch, connected):
    launcher.run()
    assert resend.api_key == "re_test"

    monkeypatch.delenv("RESEND_API_KEY")
    monkeypatch.setenv("X_DEBUG", "true")
    launcher.run()
    assert len(connected) == 2
