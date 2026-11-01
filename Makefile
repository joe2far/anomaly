.PHONY: install dev backend frontend test lint clean init smr

install:
	cd backend && uv sync --extra dev --extra lidar
	cd frontend && npm install

init:
	cd backend && uv run anomaly init

# Download the NMS SMR (CC BY 4.0) into data/sources/smr.geojson (gitignored).
# Whole country by default (~151k records); narrow it with e.g.
#   make smr SMR_ARGS="--county Roscommon"
#   make smr SMR_ARGS="--bbox 578000,782000,579000,783000"
smr:
	cd backend && uv run anomaly fetch-smr $(SMR_ARGS)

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
