import os

import pytest

# Tests must not load production database credentials or send email.
os.environ["DESKCONN_DATABASE_URL"] = "postgresql+asyncpg://test:test@127.0.0.1:1/test"
os.environ["X_DEBUG"] = "true"
os.environ.setdefault("DESKCONN_ACCOUNT_PRIVATE_KEY", "01" * 32)


@pytest.fixture(autouse=True)
def no_dotenv(monkeypatch):
    """Keeps the developer's .env out of the tests."""
    monkeypatch.setattr("deskconn.config.load_dotenv", lambda: None)
