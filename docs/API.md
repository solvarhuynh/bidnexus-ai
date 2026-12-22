# Hợp đồng API

## Đã triển khai

| Method và path | Response |
| --- | --- |
| GET `/health` | 200 `{"status":"ok"}` |
| GET `/ready` | 200 `{"status":"ready","database":"ok"}` hoặc 503 với `status=not_ready` và `database=not_configured/unavailable` |

Probe dùng cho môi trường nội bộ và phản hồi không chứa định danh DB hay lỗi driver. Xem OpenAPI hiện hành qua backend `/docs`.

## API prototype synthetic

| Method và path | Đầu vào và đầu ra |
| --- | --- |
| GET `/api/v1/demo` | Metadata dataset, tham số mặc định, gói A/B/C, doanh nghiệp X/Y/Z, điều kiện gói D và trang bằng chứng PDF. |
| POST `/api/v1/demo/recalculate` | JSON `ScenarioControls`. Trả ID, thời điểm, phiên bản dataset, phương án cơ sở và kịch bản, trạng thái solver, lý do, liên danh, Fair Share, mô phỏng và thời gian xử lý. |
| GET `/api/v1/demo/documents/sample` | Tải PDF mẫu synthetic của gói D. |
| GET `/api/v1/demo/documents/sample-analysis` | Phân tích PDF mẫu. Có thể truyền `query` tối đa 200 ký tự. |
| POST `/api/v1/demo/documents/analyze` | `multipart/form-data` với `file` PDF tối đa 5 MiB và trường `query` tùy chọn. Trả hash, phiên bản, trang, đoạn, gợi ý chưa xác minh và cờ OCR. |

Lấy `defaults` từ `GET /api/v1/demo` rồi chỉnh trường cần thử. `cost_deltas_vnd` dùng VND nguyên, `minimum_margin_bps` và `workload_bps` dùng điểm cơ bản, với `10000` là 100%. `locked_ids` giữ trạng thái chọn của phương án cơ sở, `forced_ids` yêu cầu chọn và `withdrawn_ids` loại ứng viên. Kịch bản hợp lệ nhưng vô nghiệm trả HTTP 200 với trạng thái `INFEASIBLE`. Dữ liệu điều khiển sai trả 422. Lỗi upload được phân biệt theo loại, giới hạn, thời gian và tình trạng parser. Dữ liệu demo và kết quả xử lý nằm trong request/response hoặc phiên xem hiện tại.

## Thiết kế API nghiệp vụ có lưu trữ

Các route dưới đây dự kiến theo prefix `/api/v1`. Kiểu sử dụng các contract trong [DATA_CONTRACTS.md](DATA_CONTRACTS.md). Các payload command chi tiết sẽ được xác nhận trong milestone sở hữu trước khi đăng ký route.

| Method và đường dẫn tương đối | Đầu vào và ý nghĩa của response dự kiến |
| --- | --- |
| POST `/tenders` | Metadata và tài liệu PDF được phép. 201 trả Tender và TenderDocument. |
| GET `/tenders` | Cursor, giới hạn, bộ lọc. 200 danh sách Tender cùng cursor tiếp theo. |
| GET `/tenders/{id}` | UUID. 200 Tender và tham chiếu phiên bản tài liệu. |
| POST `/tenders/{id}/analyze` | Phiên bản tài liệu và cấu hình phân tích. 202 trả mã job và đường dẫn trạng thái. |
| GET `/tenders/{id}/requirements` | Bộ lọc/version. 200 Requirement cùng Evidence và trạng thái xác minh. |
| POST `/companies` | Company và provenance. 201 Company. |
| GET `/companies/{id}` | UUID. 200 Company giới hạn trường theo quyền. |
| GET `/companies/{id}/capacity` | Khoảng thời gian. 200 các ResourceAvailability. |
| POST `/eligibility/evaluate` | IDs gói, subject và phiên bản rule. 200 EligibilityResult. |
| POST `/consortia/search` | Gói, năng lực thiếu và tập ứng viên đã cấp quyền. 200 danh sách tổ hợp kèm giải thích. |
| POST `/consortia/evaluate` | Gói và consortium. 200 EligibilityResult. |
| POST `/consortia/fair-share` | Consortium và phiên bản hàm giá trị. 200 đóng góp VND theo UUID thành viên. |
| POST `/simulations/run` | ScenarioVersion và seed. 200 SimulationResult. |
| POST `/optimization/solve` | ScenarioVersion và giới hạn thời gian. 200 OptimizationResult, kể cả INFEASIBLE. |
| POST `/scenarios` | Tên và giả định ban đầu. 201 Scenario và ScenarioVersion. |
| POST `/scenarios/{id}/recalculate` | Phiên bản hiện tại và thay đổi. 201 snapshot và kết quả tính. |
| POST `/scenarios/{id}/approve` | Phiên bản cần duyệt và quyết định. 201 Approval. |
| POST `/scenarios/{id}/undo` | Phiên bản hiện tại và phiên bản đích. 201 tạo snapshot mới. |
| POST `/exports` | Approval và định dạng DOCX/XLSX. 201 tham chiếu bản xuất có kiểm soát quyền. |

Dùng JWT để xác thực, tenant từ ngữ cảnh xác thực, RBAC cho thao tác và kiểm ownership cho từng thực thể. Thiết kế 401 khi chưa xác thực, 403 khi thiếu quyền thao tác, 404 cho bản ghi không nhìn thấy, 409 khi version cũ/xung đột, 422 khi payload sai, 503 khi dependency tạm thời mất. Lỗi có mã ổn định, thông điệp an toàn và correlation ID. Các lệnh ghi hỗ trợ khóa idempotency khi milestone có retry và dùng kiểm tra phiên bản trước khi lưu. Với tác vụ dài, cần chốt hợp đồng poll job trước khi đưa endpoint 202 vào sử dụng.
