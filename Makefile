.PHONY: up down check

up:
	docker compose up --build --wait

down:
	docker compose down

check:
	cd backend/full-stack/backend && uv run --locked ruff check . && uv run --locked pytest
	cd backend/full-stack/frontend && npm run lint && npm run typecheck && npm run build
