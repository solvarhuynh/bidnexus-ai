# BidNexus AI

BidNexus AI hỗ trợ doanh nghiệp đọc hồ sơ thầu, đánh giá năng lực, lập phương án liên danh, mô phỏng vận hành và chọn danh mục dự thầu. Dự án thuộc VNPT AI Hackathon 2026, Track 1 – The Dreamer, Đề 06 Bidding, với phạm vi đầu tiên là dịch vụ vệ sinh công nghiệp và vận hành cơ sở.

Prototype local có hai luồng. Hồ sơ PDF mẫu hoặc tải lên được tách trang, tra cứu và hiển thị bằng chứng. Luồng quyết định chạy trên fixture synthetic đã xác minh để đánh giá điều kiện, tìm liên danh, tính Fair Share, tối ưu danh mục và so sánh kịch bản. [Kịch bản demo](docs/DEMO.md) và [tiến độ](docs/PROGRESS.md) ghi cách thử, bằng chứng và giới hạn.

## Bản đồ repository

Nhóm có ba vai trò kỹ thuật trong repo. Trong giai đoạn nền tảng, người khởi tạo phụ trách tích hợp cả ba module và sẽ tập trung vào AI/ML khi nhóm tiếp nhận phần việc. Kinh tế/BA phối hợp xác nhận nghiệp vụ và giả định ngoài repo.

| Thư mục | Phạm vi sở hữu |
| --- | --- |
| [AI/ML](backend/ai-ml/README.md) | Người khởi tạo. Dữ liệu, OCR, phân loại, truy xuất, trích xuất và đánh giá mô hình. |
| [Optimization](backend/optimization/README.md) | Vai trò Optimization/AI. Rule engine, liên danh, Fair Share, solver và mô phỏng. |
| [Full-stack](backend/full-stack/README.md) | Vai trò Full-stack. FastAPI, React, tích hợp đầu cuối, phân quyền, audit và xuất báo cáo theo milestone. |

`docs/` giữ tài liệu kiến trúc, hợp đồng và lộ trình. `data/` giữ fixture demo dùng chung. Compose, cấu hình môi trường mẫu, Makefile và CI đặt ở cấp repo để cả nhóm có cùng điểm chạy và kiểm tra.

## Khởi động với Docker Compose

Cài và chạy Docker với Compose v2 trở lên. Từ thư mục repo trên PowerShell, tạo cấu hình local nếu chưa có.

```powershell
Copy-Item .env.example .env
notepad .env
```

Điền `POSTGRES_PASSWORD` riêng cho máy. Các giá trị còn lại có mặc định local. Cổng frontend lấy từ `APP_PORT`, mặc định 8080. Cổng backend là 8000. PostgreSQL chỉ mở trong mạng Compose.

```powershell
docker compose up --build --wait
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/ready
```

- Giao diện tại `http://127.0.0.1:8080`, gọi FastAPI qua Nginx cùng origin. Mở **Điều hành kịch bản** để thử tăng chi phí gói B hoặc cho đối tác Y rút. Chỉ dùng PDF synthetic hoặc tài liệu thử nghiệm phi nhạy cảm cho bản local.
- OpenAPI tại `http://127.0.0.1:8000/docs`. `/health` trả `200` khi FastAPI chạy. `/ready` trả `200` sau `SELECT 1` hoặc `503` khi chưa cấu hình hay PostgreSQL không sẵn sàng.
- Dừng bằng `docker compose down`. Docker giữ volume PostgreSQL giữa các lần chạy. Khi dùng volume đã khởi tạo, giữ cấu hình DB tương ứng hoặc đổi mật khẩu trong DB cùng lúc với `.env`.

## Phát triển và kiểm tra local

Cài uv, Python 3.11 và Node.js 22.13+ trong dòng 22 LTS hoặc Node.js 24 LTS. Dùng hai terminal từ thư mục repo.

```powershell
Set-Location backend/full-stack/backend
uv python install 3.11
uv sync --locked
uv run --locked python -m uvicorn bidnexus.main:app --reload
```

Backend chạy được ở chế độ chỉ kiểm liveness khi chưa khai báo DB. Với PostgreSQL chạy ngoài Compose và `.env` trỏ đến đúng host/port, dùng `uv run --locked --env-file ../../../.env python -m uvicorn bidnexus.main:app --reload` từ thư mục backend.

```powershell
Set-Location backend/full-stack/frontend
npm ci
npm run dev
```

Mở URL Vite in ra, mặc định `http://127.0.0.1:5173`. Proxy Vite mặc định gọi backend tại `127.0.0.1:8000`. Có thể chạy Vite với backend Compose trên cùng cổng bằng cách bỏ bước Uvicorn. Dùng `BIDNEXUS_BACKEND_URL` trong môi trường của Vite nếu backend có địa chỉ khác.

```powershell
Push-Location backend/full-stack/backend
uv run --locked ruff check .
uv run --locked python -m pytest
Pop-Location
Push-Location backend/full-stack/frontend
npm run lint
npm run typecheck
npm run build
Pop-Location
```

## Tài liệu

- [AGENTS.md](AGENTS.md) và [ROADMAP.md](docs/ROADMAP.md) cho quy trình và thứ tự phát triển.
- [PRODUCT.md](docs/PRODUCT.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md), [API.md](docs/API.md), [DATA_CONTRACTS.md](docs/DATA_CONTRACTS.md) cho phạm vi, ranh giới và hợp đồng.
- [DATASET.md](docs/DATASET.md), [AI_EVALUATION.md](docs/AI_EVALUATION.md), [OPTIMIZATION.md](backend/optimization/OPTIMIZATION.md) cho dữ liệu, đánh giá và thuật toán.
- [SECURITY.md](docs/SECURITY.md) và [DEMO.md](docs/DEMO.md) cho kiểm soát và ca nghiệm thu.
