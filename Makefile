.PHONY: demo seed-demo test test-portal lint fmt help

help:
	@echo "OwlSOC — common tasks"
	@echo "  make demo         Stand up DB + API + portal locally, seeded with demo data (Ctrl-C to stop)."
	@echo "  make test         Run the Python test suite in replay mode."
	@echo "  make test-portal  Run the portal (vitest) tests."
	@echo "  make lint         ruff + black --check."
	@echo "  make fmt          Apply black + ruff --fix."

# One-command local bring-up: ephemeral Postgres + API + portal, seeded with the eval cases as
# realistic demo data, deterministic tier (no API key, no network). Prints URL + logins.
demo:
	uv run python -m scripts.run_local

# Seed an already-running DATABASE_URL (advanced; `make demo` does this for you).
seed-demo:
	uv run python -m scripts.seed_demo

test:
	REPLAY_MODE=true uv run pytest -q

test-portal:
	cd portal && npm test

lint:
	uv run ruff check . && uv run black --check .

fmt:
	uv run black . && uv run ruff check . --fix
