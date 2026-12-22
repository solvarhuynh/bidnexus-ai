# Backend · FastAPI

Vai trò Full-stack phụ trách điểm vào HTTP, cấu hình, Pydantic contract, PostgreSQL, Docker và tích hợp runtime. Người khởi tạo phụ trách phần nền tảng trong giai đoạn đầu.

| Vị trí | Phạm vi |
| --- | --- |
| [API và probes](src/bidnexus/api/) | Endpoint demo, PDF, health, readiness và kiểm tra ranh giới HTTP. |
| [Contracts](src/bidnexus/contracts/models.py) | Kiểu dữ liệu và kiểm tra ràng buộc dùng chung. |
| [PDF](src/bidnexus/documents.py) | Mã đọc PDF do AI/ML phụ trách. |
| [Decision](src/bidnexus/decision/) | Eligibility, liên danh, Shapley, CP-SAT và mô phỏng do Optimization phụ trách. |
| [Tests](tests/) | Test đơn vị, contract, HTTP qua ASGI và readiness. |

[React/Vite](../frontend/) và [Expo Go](../mobile/) nằm ngang cấp với backend. [Thiết kế web](../frontend/DESIGN.md) ghi lại quy ước UI. [AI/ML](../ai/README.md) quản lý thực nghiệm và bằng chứng. [Decision Engine](../decision-engine/README.md) quản lý thuật toán, giả định và các ca thử.

Chạy từ thư mục này bằng Python 3.11 và uv. Biến môi trường local nằm trong một tệp `.env` ở gốc repo.

```powershell
uv sync --locked
uv run --locked --env-file ../.env python -m uvicorn bidnexus.main:app --reload
```

Kiểm tra cục bộ bằng `uv run --locked ruff check .` và `uv run --locked pytest`. [Cách chạy và deploy](../docs/DEVELOPMENT.md), [hợp đồng API](../docs/ARCHITECTURE.md#hợp-đồng-api) và [lộ trình](../docs/PROGRESS.md#lộ-trình).
