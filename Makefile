.PHONY: setup db down

IMAGE := xconnio/deskconn-account-service
VERSION := $(shell git describe --tags --always)

-include .env
export $(shell sed 's/=.*//' .env 2>/dev/null || true)

REQUIRED_VARS = DESKCONN_ACCOUNT_AUTHID DESKCONN_ACCOUNT_PRIVATE_KEY

# check for missing or empty envs
define check_defined
    @: $(foreach v,$(1),$(if $(filter-out "",$(strip $($(v)))),,$(error Missing or empty environment variable: $(v))))
endef

install_uv:
	@if ! command -v uv >/dev/null 2>&1; then \
  		curl -LsSf https://astral.sh/uv/install.sh | sh; \
  	fi

setup:
	[ -e .env ] || cp example.env .env
	make install_uv
	uv sync --locked

format:
	uv run --locked ruff format .

lint:
	uv run --locked ruff check .

test:
	uv run --locked pytest -s -v tests

clean:
	rm -rf *.egg-info build

run:
	$(call check_defined,$(REQUIRED_VARS))
	uv run --locked python -m deskconn

migration:
	uv run --locked alembic revision --autogenerate -m "$(name)"

migrate:
	uv run --locked alembic upgrade head

# Postgres only: SQLite needs no setup.
db:
	docker compose --profile postgres up -d postgres
	until docker compose exec -T postgres pg_isready -U postgres -d postgres >/dev/null 2>&1; do sleep 1; done
	docker compose exec -T postgres /docker-entrypoint-initdb.d/01-init.sh

down:
	docker compose down

DOCKER_BUILD := docker buildx build --platform linux/amd64 -t $(IMAGE):$(VERSION) -t $(IMAGE):latest

build-docker:
	$(DOCKER_BUILD) .

push-docker:
	@[ "$$CI" = true ] || { echo "push-docker only runs in CI"; exit 1; }
	$(DOCKER_BUILD) --push .

run-docker:
	docker compose up deskconn-account-service
