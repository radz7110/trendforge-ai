.PHONY: install install-dev lint format test test-cov clean run-api run-scheduler migrate-create migrate-upgrade

# ── Installation ──────────────────────────────────────────────
install:
	.venv/bin/pip install -e .
	@echo "✓ TrendForge AI installed"

install-dev: install
	.venv/bin/pip install -e ".[dev]"
	.venv/bin/pre-commit install
	@echo "✓ Dev dependencies installed"

# ── Code Quality ─────────────────────────────────────────────
lint:
	.venv/bin/ruff check .

format:
	.venv/bin/ruff format .

lint-types:
	.venv/bin/mypy shared apps modules

# ── Testing ──────────────────────────────────────────────────
test:
	.venv/bin/pytest -v

test-cov:
	.venv/bin/pytest --cov=. --cov-report=term-missing

# ── Application ──────────────────────────────────────────────
run-api:
	.venv/bin/uvicorn apps.api.main:app --host $(API_HOST) --port $(API_PORT) --reload

run-scheduler:
	.venv/bin/python -m apps.ingestion.scheduler

# ── Database ─────────────────────────────────────────────────
migrate-create:
	@read -p "Migration message: " msg; \
	.venv/bin/alembic -c apps/warehouse/alembic.ini revision --autogenerate -m "$$msg"

migrate-upgrade:
	.venv/bin/alembic -c apps/warehouse/alembic.ini upgrade head

migrate-downgrade:
	.venv/bin/alembic -c apps/warehouse/alembic.ini downgrade -1

# ── Utilities ────────────────────────────────────────────────
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache dist build *.egg-info

shell:
	.venv/bin/python -c "import IPython; IPython.start_ipython()"

db-shell:
	.venv/bin/sqlite3 data/trendforge.db

# ── Docker (production) ──────────────────────────────────────
# docker-build:
# 	docker build -t trendforge-ai .
#
# docker-run:
# 	docker run -p 8000:8000 --env-file .env trendforge-ai
