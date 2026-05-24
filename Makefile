.PHONY: install dev backend frontend test lint clean init

install:
	cd backend && uv sync --extra dev
	cd frontend && npm install

init:
	cd backend && uv run anomaly init

backend:
	cd backend && uv run uvicorn anomaly.api.app:app --reload --port 8000

frontend:
	cd frontend && npm run dev

# `make dev` runs backend + frontend together. Stop with Ctrl-C; the trap kills both.
dev:
	@trap 'kill 0' INT; \
		(cd backend && uv run uvicorn anomaly.api.app:app --reload --port 8000) & \
		(cd frontend && npm run dev) & \
		wait

test:
	cd backend && uv run pytest -v

lint:
	cd backend && uv run ruff check anomaly tests

clean:
	rm -rf backend/.venv backend/.pytest_cache backend/anomaly.egg-info
	rm -rf frontend/node_modules frontend/dist
	rm -rf data/runs data/cache
