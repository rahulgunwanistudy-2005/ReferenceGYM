# Referee Gym. Run `make setup` once, then `make dev`.
API := services/api
WEB := apps/web
PY := cd $(API) && PYTHONPATH=.:../.. .venv/bin/python
MODELS ?= gemini-4-hydrogen

.PHONY: setup dev api web migrate seed export train eval baseline agreement adaption test check e2e screenshots

setup:
	cd $(API) && uv sync
	pnpm --dir $(WEB) install

dev:
	$(MAKE) -j2 api web

api: migrate
	cd $(API) && .venv/bin/uvicorn app.main:app --reload --port 8000

web:
	pnpm --dir $(WEB) dev

migrate:
	cd $(API) && .venv/bin/alembic upgrade head

# Papers and seeds live in data/ and are rebuilt deterministically; this refreshes what the site serves.
seed: migrate export

export:
	$(PY) -m tools.export_web

train:
	$(PY) -m eval.train_matcher

eval:
	$(PY) -m eval.injection_validity
	$(PY) -m eval.simulated_reviews
	$(PY) -m eval.adversarial
	$(PY) -m eval.performance

baseline:
	$(PY) -m eval.ai_baseline --models $(MODELS)

agreement:
	$(PY) -m eval.agreement $(abspath $(LABELS))

adaption:
	$(PY) -m eval.export_adaption

test:
	cd $(API) && .venv/bin/pytest --cov
	pnpm --dir $(WEB) test

check:
	cd $(API) && .venv/bin/ruff check . ../../eval && .venv/bin/ruff format --check . ../../eval
	cd $(API) && .venv/bin/mypy --strict engine app ../../eval
	$(MAKE) test
	pnpm --dir $(WEB) lint
	pnpm --dir $(WEB) typecheck

e2e:
	pnpm --dir $(WEB) e2e

screenshots:
	pnpm --dir $(WEB) screenshots
