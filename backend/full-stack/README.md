# Full-stack · FastAPI

[src/bidnexus/](src/bidnexus/) chứa điểm vào FastAPI, HTTP API, cấu hình, workspace persistence (PostgreSQL hoặc SQLite local), tender/document routes và scenario orchestration. API hồ sơ gọi [AI/ML](../ai/README.md) để đọc PDF. API kịch bản gọi [Decision Engine](../decision-engine/README.md) để tính eligibility, liên danh, danh mục và mô phỏng. Các package khai báo dependency trong `pyproject.toml` và trao đổi dữ liệu qua [schema dùng chung](../common/src/bidnexus_common/models.py).

[tests/](tests/) kiểm API qua ASGI, cấu hình, readiness, tender ingestion, requirement verification, scenario versioning, approval và DOCX export. Full-stack cũng phụ trách [web React](../../frontend/web/) và [app Expo](../../frontend/app/).

[Cách chạy backend và kiểm thử](../README.md)
