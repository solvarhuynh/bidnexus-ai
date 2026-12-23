# Backend workspace

Mỗi workspace có `src/`, `tests/` và `pyproject.toml`. Một lockfile uv ở `backend/` khóa phiên bản cho toàn bộ backend.

| Vị trí | Mã và quyền sở hữu |
| --- | --- |
| [ai/](ai/README.md) | AI/ML phụ trách `bidnexus_ai`, gồm bộ đọc PDF, truy xuất theo từ khóa và cấu hình thực nghiệm. |
| [decision-engine/](decision-engine/README.md) | Optimization phụ trách `bidnexus_decision`, gồm liên danh, Shapley, CP-SAT và mô phỏng. |
| [full-stack/](full-stack/README.md) | Full-stack phụ trách `bidnexus`, gồm FastAPI, PostgreSQL và điều phối các luồng. |
| [common/](common/src/bidnexus_common/models.py) | Schema Pydantic dùng chung, có test hợp đồng riêng. |

FastAPI gọi `bidnexus_ai` và `bidnexus_decision` qua import Python. Cả ba package dùng `bidnexus_common` để chia sẻ kiểu dữ liệu và validation. Docker và Modal cài các workspace thành package, bao gồm bộ đọc PDF được gọi từ một tiến trình Python riêng.

Chạy từ `backend/` với Python 3.11. Biến môi trường local nằm trong `.env` ở gốc repo.

```powershell
uv sync --locked --all-packages
uv run --locked --all-packages ruff check .
uv run --locked --all-packages pytest
uv run --locked --package bidnexus --env-file ../.env python -m uvicorn bidnexus.main:app --reload
```

[Cách chạy web, app và deploy](../docs/DEVELOPMENT.md) · [Kiến trúc và API workspace](../docs/ARCHITECTURE.md#api-workspace-chính)
