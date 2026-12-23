# Full-stack · FastAPI

[src/bidnexus/](src/bidnexus/) chứa điểm vào FastAPI, HTTP API, cấu hình, adapter PostgreSQL và điều phối kịch bản demo. API hồ sơ gọi [AI/ML](../ai/README.md) để đọc PDF. API kịch bản gọi [Decision Engine](../decision-engine/README.md) để tính liên danh, danh mục và mô phỏng. Các package khai báo dependency trong `pyproject.toml` và trao đổi dữ liệu qua [schema dùng chung](../common/src/bidnexus_common/models.py).

[tests/](tests/) kiểm API qua ASGI, cấu hình, readiness và tích hợp fixture. Full-stack cũng phụ trách [web React](../../frontend/web/) và [app Expo](../../frontend/app/).

[Cách chạy backend và kiểm thử](../README.md)
