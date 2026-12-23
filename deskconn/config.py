"""The service's settings, from the environment and .env. Read when used, so importing a module needs none:
each entry point calls load() first, then checks the ones it needs."""

import os

from dotenv import load_dotenv


def load() -> None:
    load_dotenv()


def required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"'{name}' missing in environment variables.")
    return value


def database_url() -> str:
    return required("DESKCONN_DATABASE_URL")


def debug() -> bool:
    return os.getenv("X_DEBUG", "false").lower() in ("true", "1", "yes", "on")


def cli_login_url() -> str:
    return os.getenv("DESKCONN_CLI_LOGIN_URL", "https://web.deskconn.com/cli/authorize")


def share_url() -> str:
    return os.getenv("DESKCONN_SHARE_URL", "https://share.deskconn.com").rstrip("/")
