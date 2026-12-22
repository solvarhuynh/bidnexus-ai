.PHONY: up down check

up:
	docker compose up --build --wait

down:
	docker compose down

check:
	cd backend/platform/backend && uv run --locked ruff check . && uv run --locked pytest
	cd backend/platform/frontend && npm run lint && npm run typecheck && npm run build
