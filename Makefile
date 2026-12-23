.PHONY: up down check check-ai check-decision check-api check-web

up:
	docker compose up --build --wait

down:
	docker compose down

# Thành viên 1 · AI
check-ai:
	uv run --locked --all-packages pytest ai/tests contracts/tests -q

# Thành viên 2 · Decision
check-decision:
	uv run --locked --all-packages pytest decision/tests -q

# Thành viên 3 · Product
check-api:
	uv run --locked --all-packages pytest product/api/tests -q

check-web:
	cd product/web && npm run lint && npm run typecheck && npm run build

check:
	uv run --locked --all-packages ruff check .
	uv run --locked --all-packages pytest
	cd product/web && npm run lint && npm run typecheck && npm run build
