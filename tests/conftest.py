import os
import typing
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest
from xconn._framework.async_ import register_async
from xconn.types import Invocation

from deskconn.app import app
from tests.router import RegistrationSession

# Tests must not load production database credentials or send email.
os.environ["DESKCONN_DATABASE_URL"] = "postgresql+asyncpg://test:test@127.0.0.1:1/test"
os.environ["X_DEBUG"] = "true"
os.environ.setdefault("DESKCONN_ACCOUNT_PRIVATE_KEY", "01" * 32)


@pytest.fixture(autouse=True)
def no_dotenv(monkeypatch):
    """Keeps the developer's .env out of the tests."""
    monkeypatch.setattr("deskconn.config.load_dotenv", lambda: None)


def db_depends(handler):
    """The Depends a handler declares for its `db` parameter."""
    return typing.get_type_hints(handler, include_extras=True)["db"].__metadata__[0]


@pytest.fixture
def db():
    return MagicMock(commit=AsyncMock())


@pytest.fixture
def call(monkeypatch, db):
    """Registers a procedure as the router would, with the database dependency replaced by db."""

    async def call(uri, args, details, kwargs=None):
        handler = app.procedures[uri]

        @asynccontextmanager
        async def dependency():
            yield db

        monkeypatch.setattr(db_depends(handler), "dependency", dependency)
        session = RegistrationSession()
        await register_async(session, uri, handler)
        return await session.handlers[uri](Invocation(args, kwargs or {}, details))

    return call
