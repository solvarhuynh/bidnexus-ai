# product/ · Thành viên 3

Mọi thứ người dùng và giám khảo chạm vào đều nằm ở đây. Workspace này gánh nhóm Mức độ hoàn thiện MVP (V2, 30 điểm) và Triển khai và mở rộng (V2, 20 điểm). Nhóm thứ hai cũng là tiêu chí phân định khi hòa điểm.

| Thư mục | Nội dung | Kiểm tra |
| --- | --- | --- |
| [api/](api/README.md) | FastAPI `bidnexus_api`: hồ sơ, điều khoản, kịch bản, duyệt, DOCX, lưu trữ PostgreSQL hoặc SQLite | `make check-api` |
| [web/](web/) | React + Vite + Nginx, màn chính `/#workspace`. [DESIGN.md](web/DESIGN.md) | `make check-web` |
| [mobile/](mobile/) | Expo Go, gọi API demo trên Modal | `npm run typecheck` |
| [deploy/](deploy/) | Modal (`modal_app.py`), smoke test, `requirements.txt` xuất từ `uv.lock` | `python product/deploy/smoke.py <origin>` |

## Việc cần làm cho vòng thi

1. **Demo public có workspace.** Hiện bản Modal chỉ chạy demo synthetic. Cần auth tối thiểu (mã mời hoặc magic link), tenant theo tài khoản và PostgreSQL managed, để giám khảo tự chạy luồng PDF → DOCX.
2. **Màn "Hộp thư cơ hội".** Hiển thị danh sách gói mới, cho mỗi gói `P(win)`, giá đề xuất và cảnh báo vỡ năng lực. Người dùng chọn nộp hoặc bỏ, kèm lý do.
3. **Màn rủi ro danh mục.** Bản đầu đã chạy ở `/#risk`: bảng so sánh, xác suất thiếu người theo tuần, thanh trượt α, dữ liệu giả định. Còn thiếu biểu đồ phân phối và lưu kịch bản. Mục tiêu: biểu đồ phân phối lợi nhuận và xác suất thiếu người theo tuần. Thanh trượt α (mức chấp nhận rủi ro).
4. **Tích hợp VNPT.** SmartReader (OCR) qua `ai/`. SmartBot làm trợ lý hỏi đáp trên HSMT, trả lời có trích trang nguồn.
5. **Đo hiệu năng và bảo mật.**
   - Đo p95 thời gian tính lại.
   - Viết test truy cập chéo tenant.
   - Ghi chính sách lưu trữ dữ liệu theo Nghị định 13/2023/NĐ-CP.

Docker build từ gốc repo: `docker build -f product/api/Dockerfile .` và `docker compose up --build --wait`.
