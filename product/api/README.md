# product/api · FastAPI

[src/bidnexus_api/](src/bidnexus_api/) chứa điểm vào FastAPI ([main.py](src/bidnexus_api/main.py)), HTTP routes trong `api/`, cấu hình, kho workspace và xuất DOCX. Kho workspace là một bảng `workspace_records` có CAS revision, chạy trên PostgreSQL hoặc SQLite.

- API hồ sơ gọi [`bidnexus_ai`](../../ai/README.md) để đọc PDF.
- API kịch bản gọi [`bidnexus_decision`](../../decision/README.md) để tính eligibility, liên danh, danh mục và mô phỏng.
- Dữ liệu trao đổi qua [`bidnexus_contracts`](../../contracts/src/bidnexus_contracts/models.py).

[tests/](tests/) kiểm API qua ASGI: cấu hình, readiness, nạp hồ sơ, xác minh điều khoản, phiên bản kịch bản, duyệt và DOCX.

```powershell
uv run --locked --all-packages pytest product/api/tests -q                                   # từ gốc repo
uv run --locked --package bidnexus-api --env-file .env python -m uvicorn bidnexus_api.main:app --reload
```

[Danh sách route](../../docs/architecture.md#api-workspace-chính)
