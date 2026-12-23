.PHONY: up down check

up:
	docker compose up --build --wait

down:
	docker compose down

check:
	cd backend && uv run --locked --all-packages ruff check . && uv run --locked --all-packages pytest
	cd frontend/web && npm run lint && npm run typecheck && npm run build
