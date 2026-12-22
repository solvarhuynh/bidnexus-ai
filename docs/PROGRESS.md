# Tiến độ

## Nền tảng và prototype synthetic · 22/12/2026

Giữ ba thư mục theo vai trò và dùng FastAPI modular monolith, React/Vite/Nginx và PostgreSQL. Người khởi tạo phụ trách AI/ML và tích hợp cả ba vai trò trong giai đoạn nền tảng. Kinh tế/BA phối hợp ngoài repo. Xem quy trình tại [AGENTS.md](../AGENTS.md) và các luồng tại [ARCHITECTURE.md](ARCHITECTURE.md).

| Phần | Trạng thái | Phạm vi bàn giao |
| --- | --- | --- |
| Nền tảng | **IMPLEMENTED · TESTED** | FastAPI, readiness, Pydantic, React, Compose, lockfiles và cấu hình CI. Workflow GitHub Actions chờ lần chạy trên GitHub. |
| Dữ liệu | **IMPLEMENTED · TESTED** | Fixture A/B/C và X/Y/Z. Bộ sinh theo seed tạo 20 doanh nghiệp, 8 gói và 5 kịch bản stress. API quyết định dùng fixture cố định. |
| Document Intelligence | **PARTIAL · TESTED** | Upload và mẫu PDF, hash, trang, đoạn, truy xuất từ khóa, bằng chứng và cờ OCR. Gợi ý có trạng thái chưa xác minh. Điều kiện demo được duyệt thủ công và có nguồn PDF mẫu. |
| Năng lực, liên danh và Fair Share | **IMPLEMENTED · TESTED** | Quy tắc PASS/FAIL/UNKNOWN, lịch, phạm vi điều kiện và consent. Duyệt tổ hợp chứa doanh nghiệp gốc, kiểm ứng viên rút và chia Shapley theo tập thành viên. |
| Danh mục và mô phỏng | **IMPLEMENTED · TESTED** | CP-SAT, kiểm nguồn lực theo khoảng thời gian, giá sàn, xung đột và chọn bắt buộc. Mô phỏng công suất, SLA và khoảng chi phí theo seed. Lợi nhuận có điều kiện theo giả định trúng và thực hiện. |
| Live Control và báo cáo | **PARTIAL · TESTED** | Giao diện so sánh cơ sở/kịch bản, lý do, tài nguyên, thời gian tính, lịch sử trong phiên và bản xem báo cáo. PostgreSQL phục vụ readiness. |
| API VNPT và đánh giá mô hình | **BLOCKED** | Có interface OCR. Tích hợp SmartReader/SmartBot cần tài liệu API và quyền truy cập. PhoBERT, Hybrid RAG, reranker và benchmark cần tập HSMT có quyền sử dụng, nhãn và split. |
| Vận hành môi trường chia sẻ | **NOT IMPLEMENTED** | Lưu nghiệp vụ, xác thực/tenant/RBAC, phân quyền tài liệu, phê duyệt, undo bền vững, nhật ký và xuất DOCX/XLSX. |

### Bằng chứng nghiệm thu

| Môi trường | Lệnh và quan sát |
| --- | --- |
| Backend local · Python 3.11 | Trong `backend/full-stack/backend`, `uv run --locked ruff check .` qua và `uv run --locked python -m pytest -q` qua 42 ca. Unit và HTTP qua ASGI, mock DB trong test readiness. QA chạy độc lập cũng qua 42 ca. |
| Frontend · Node 22.24.0 | Docker build chạy `npm ci` và `npm run build`. `npm run lint` và `npm run typecheck` qua trong image build. Rollup cảnh báo annotation từ Zod và vẫn tạo bundle. |
| Docker Compose local | `docker compose -p bidnexus-foundation-check up --build --wait` đưa cả ba service lên healthy. FastAPI trực tiếp và Nginx nhận readiness từ PostgreSQL thật. |
| Playwright qua Nginx | Thấy B+C lãi 205 triệu VND, A+C lãi 160 triệu sau tăng chi phí B, ép A+B vô nghiệm do cần 14 người trong khi có 12, và Y rút thì X+Z. Kiểm PDF mẫu, multipart upload, văn bản trang nguồn, báo cáo và chiều ngang tại 390 px. |
| Playwright qua Vite | Frontend kiểm điểm vào phát triển với Uvicorn thật sau khi giữ Host gốc qua proxy Vite. Các ca kịch bản, reset, upload và trạng thái lỗi PDF đã qua. |
| Phản hồi local | 20 POST nối tiếp qua HTTP/Nginx trên bốn kịch bản demo. p95 40,48 ms, lớn nhất 44,52 ms, tính từ gửi request đến đọc JSON. Đây là số đo của một lần chạy local với fixture nhỏ. |
| QA bảo mật | Đã rà soát local luồng PDF, consent, biên API và hash/integrity dependency. Chưa tra cơ sở dữ liệu advisory hoặc kiểm thử môi trường chia sẻ. Đã sửa `.gitignore` để checkout mới có script mà test và hướng dẫn sử dụng. |

### Mốc tiếp theo

Xác nhận quyền sử dụng HSMT và thông tin tích hợp VNPT. Hoàn thiện luồng xác minh điều khoản theo trang trước khi chuyển bằng chứng từ hồ sơ mới vào rule engine. Gắn phiên bản, quyền và audit khi lưu kịch bản. Xem [kế hoạch dữ liệu](DATASET.md), [lộ trình](ROADMAP.md) và [cách chạy demo](DEMO.md).
