# Platform

**Phụ trách** Vai trò Full-stack. Người khởi tạo đang phụ trách nền tảng và tích hợp cho tới khi nhóm tiếp nhận.

Phạm vi theo mục 11.1 của proposal gồm API, frontend, Live Control Center, phân quyền, nhật ký, export, Docker/deploy và tích hợp luồng bảy bước. Module nhận contract, bằng chứng và kết quả đã tính từ AI/ML và Optimization để điều phối API, trạng thái giao diện, phiên bản kịch bản và phê duyệt theo milestone.

- [backend/](backend/) chứa FastAPI, probe, adapter PostgreSQL, Pydantic contracts, API demo PDF và kịch bản, unit test và test HTTP. Các trường trong contract dùng chung cần được hai module tiêu thụ thống nhất.
- [mobile/](mobile/) chứa app Expo Go cho iOS và Android, dùng API demo trên Modal.
- [frontend/](frontend/) chứa React, Vite, proxy và các màn hình từ upload PDF đến báo cáo kịch bản synthetic.
- [Kinh nghiệm thiết kế web](frontend/DESIGN.md) ghi nguồn tham khảo, skill, font, vật liệu kính, chuyển động và cách kiểm giao diện.
- Dùng `make check` từ root hoặc các lệnh uv và npm trong [README gốc](../../README.md). Với checkout đã có `.venv` từ đường dẫn backend cũ, launcher có thể chứa đường dẫn tuyệt đối cũ. Khi đó chạy `uv venv --clear` rồi `uv sync --locked` từ thư mục backend mới để tạo lại môi trường local.

Phối hợp với [Intelligence · AI/ML](../intelligence/README.md) để tích hợp nguồn và bằng chứng, với [Decision Engine](../decision-engine/README.md) để tích hợp eligibility, kịch bản và solver. [hợp đồng API](../../docs/ARCHITECTURE.md#hợp-đồng-api), [bảo mật](../../docs/DEVELOPMENT.md#bảo-mật-và-phạm-vi-triển-khai) và [lộ trình](../../docs/PROGRESS.md#lộ-trình) ghi các hợp đồng và điều kiện nghiệm thu.
