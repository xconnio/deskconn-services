# Configuration and deployment

DeskConn Services needs its own database, SQLite or PostgreSQL, and a running
[DeskConn cloud router](https://github.com/xconnio/deskconn/tree/main/deploy/cloud-router). It joins the shared
`com.deskconn` realm as a service using CryptoSign. It reads accounts, keys and
machines only through the router's `io.xconn.iam.*` procedures and events, never
its database.

Several identifiers keep older names; see [identifiers](#identifiers).

## Environment

Run `make setup`, then edit its generated `.env`. Running it again installs the
versions in `uv.lock` and keeps `.env`. After changing a dependency in
`pyproject.toml`, run `uv lock`; `uv lock --upgrade` moves to newer versions.

| Variable | Purpose |
| --- | --- |
| `DESKCONN_DATABASE_URL` | `sqlite+aiosqlite:///<file>` or `postgresql+asyncpg://…` |
| `ACCOUNT_SERVICE_DB_USER`, `ACCOUNT_SERVICE_DB_PASSWORD` | Postgres only: the service's role; also used by `make db` |
| `ROUTER_URL` | Router WAMP endpoint; for local RawSocket, use `rs://127.0.0.1:8084/rs` |
| `DESKCONN_ACCOUNT_AUTHID` | Service identity; the supplied deployment uses `deskconn-account-service` |
| `DESKCONN_ACCOUNT_PRIVATE_KEY` | Service CryptoSign private key; its public key must match the router's configuration |
| `X_DEBUG` | When true, prints email contents including verification codes instead of sending them |
| `RESEND_API_KEY` | Required for email delivery when debug mode is disabled |
| `DESKCONN_CLI_LOGIN_URL` | Where the CLI's browser login is approved |
| `DESKCONN_SHARE_URL` | The share site, for named shares' links |

The service checks at startup that the database, router and, unless `X_DEBUG` is
on, email settings are there. Migrations need only `DESKCONN_DATABASE_URL`, and
the email template sync only `RESEND_API_KEY`.

Use deployment-specific credentials outside local development. The service's
public key goes in the router's `router.yaml`, under the `deskconn-account-service`
user, whose role lets it register its RPCs and call the `io.xconn.iam.*` it needs.

The host example defaults to a WebSocket URL; set `ROUTER_URL` explicitly to an
endpoint enabled by your router. The Python client also supports RawSocket with
`rs://`; `rss://` is not the spelling used by this transport.

## Database and migrations

The database is the service's alone; the Hub keeps its own.

- **SQLite:** one file on a local disk, such as
  `/var/lib/deskconn-services/deskconn.db`. Back it up with
  `sqlite3 deskconn.db ".backup <file>"`.
- **Postgres:** `make db` starts it and creates the service's role.

Then, on the host:

```sh
make migrate
```

With SQLite in production, migrate in the service's container instead, as root,
so the database's files keep one owner:

```sh
docker compose run --rm deskconn-account-service alembic upgrade head
```

To create a migration after a model change, against Postgres (it refuses
SQLite, where autogenerate can't match the models' schemas):

```sh
make migration name=describe_the_change
```

Review generated migrations, and check they run on both databases.

## Email

`example.env` enables `X_DEBUG=true` for local development. Verification codes
appear in service logs; no Resend API key is needed in that mode.

For actual delivery, disable debug mode and configure Resend. Email template
aliases and the sender are defined in `deskconn/email/delivery.py`; templates are in
`deskconn/email/templates.py`. After configuring the deployment's Resend account,
sync its templates with:

```sh
uv run --locked python -m deskconn.email.templates
```

## Docker

The included Compose setup shares the `deskconn` Docker network with the Hub.
Migrate the database first (above), then configure `.env` for service-to-service
addresses:

```dotenv
ROUTER_URL=rs://deskconn-hub:8084/rs
```

With SQLite, the service mounts `/var/lib/deskconn-services`. With
Postgres, use the `deskconn-account-service-postgres` host in
`DESKCONN_DATABASE_URL`.

Start the service:

```sh
make run-docker
```

The Compose service runs `xconnio/deskconn-account-service:latest`; it does not
build the local checkout automatically. Override the image to test your own
build. When running migrations from the host again, use a host-reachable
`DESKCONN_DATABASE_URL`.

## Releases

A push to `main` runs lint, the format check and the tests, then builds and
publishes the image, then restarts the service on the server. A failure at any
step stops the ones after it. Pull requests run the checks and build the image,
but publish and deploy nothing.

The deploy doesn't run migrations: apply them by hand, as above.

## Identifiers

The project is DeskConn Services, but these names are used outside this
repository, so they stay as they are. Rename one only in a change of its own,
together with whatever uses it.

| Where | Names |
| --- | --- |
| Python distribution, package | `deskconn-backend`, `deskconn` |
| Docker image | `xconnio/deskconn-account-service` |
| Compose service | `deskconn-account-service` |
| Compose containers | `deskconn-account-service-container`, `deskconn-account-service-postgres` |
| Compose network, volume | `deskconn`, `postgres_data` |
| systemd unit | `deskconn-account.service` |
| Router | realm `com.deskconn`, authid `deskconn-account-service`, procedures `com.deskconn.*` |
| Postgres | database `deskconn_account_service`, default role `account-service`, schemas `deskconn` and `share` |
| SQLite | `/var/lib/deskconn-services/deskconn.db` |
| Environment | the variables [above](#environment) |

For the complete local DeskConn stack, see the
[DeskConn self-hosting guide](https://github.com/xconnio/deskconn/blob/main/docs/self-hosting.md).
