"""The engine and its sessions: one per call, rolled back when the call ends unless something commits."""

import functools

from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from deskconn import config

# The tables' schemas on Postgres. SQLite has none.
SCHEMAS = ("deskconn", "share")


def is_sqlite(url: str) -> bool:
    return make_url(url).get_backend_name() == "sqlite"


def schema_map(url: str) -> dict:
    return {schema: None for schema in SCHEMAS} if is_sqlite(url) else {}


def make_engine(url: str, **kwargs) -> AsyncEngine:
    if not is_sqlite(url):
        return create_async_engine(url, **kwargs)

    # Wait for another connection's write rather than fail.
    engine = create_async_engine(
        url,
        connect_args={"timeout": 30},
        execution_options={"schema_translate_map": schema_map(url)},
        **kwargs,
    )

    @event.listens_for(engine.sync_engine, "connect")
    def configure(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA journal_mode = WAL")
        cursor.close()

    return engine


@functools.cache
def session_maker() -> async_sessionmaker:
    """The service's sessions, on one engine made on first use."""
    engine = make_engine(config.database_url(), echo=False)
    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False, autocommit=False)


async def get_database() -> AsyncSession:
    async with session_maker()() as session:
        yield session
