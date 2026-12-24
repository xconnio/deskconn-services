# Testing

Install test dependencies with `make setup` for a new checkout. For an existing
virtual environment, preserve your `.env` and run:

```sh
uv pip install -e '.[test]'
```

Then run:

```sh
make lint
make test
```

`make format` applies formatting. For a read-only format check:

```sh
.venv/bin/ruff format --check .
```

The test configuration supplies an isolated database URL and enables debug email
mode. Each feature has its own test file, with the database and the router's
procedures mocked:

- `tests/test_app.py`: the launcher, the registered procedures and their callers'
  roles, the schema and the error URIs
- `tests/test_config.py`: settings and starting the installed package
- `tests/test_cli_login.py`, `tests/test_email.py`, `tests/test_share.py`,
  `tests/test_sign_in.py`: the features
- `tests/test_share_keys.py`: the key vectors shared with the daemon and the share site

`tests/router.py` holds the fake router. No test connects to a real one.

`tests/test_database.py` runs the queries on a real database: on SQLite always,
and on Postgres too when `TEST_POSTGRES_URL` is set, as CI does:

```sh
TEST_POSTGRES_URL=postgresql+asyncpg://<user>:<password>@localhost/<empty database> make test
```

It drops and recreates the `share` and `deskconn` schemas there.
