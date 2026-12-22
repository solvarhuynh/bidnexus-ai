# Kiến trúc

BidNexus AI chạy dưới dạng modular monolith. Ba thư mục vai trò nằm dưới `backend/`. FastAPI chạy các package nghiệp vụ trong cùng tiến trình ứng dụng. React dùng Vite khi phát triển và Nginx trong Compose. PostgreSQL phục vụ readiness probe hiện tại.

## Hệ thống

```mermaid
flowchart LR
  UI["React · màn hình làm việc"] --> Proxy["Vite hoặc Nginx · cùng origin"]
  Proxy --> API["FastAPI"]
  API --> Probe["Readiness · SELECT 1"]
  Probe --> DB[("PostgreSQL")]
  API --> Docs["PDF · tiến trình parser riêng"]
  API --> Demo["Kịch bản synthetic"]
  Fixtures["Fixture cố định · dữ liệu sinh theo seed"] --> Demo
  Demo --> Core["Rule engine · Shapley · CP-SAT · mô phỏng"]
```

Các route demo đọc fixture JSON từ bản clone hoặc bản copy chỉ đọc trong image. Việc tính lại tạo ID, thời điểm và version nguồn trong response. Lịch sử hiển thị trong phiên giao diện. PostgreSQL hiện chưa lưu kịch bản, PDF hay hồ sơ doanh nghiệp.

## Xử lý PDF và bằng chứng

```mermaid
flowchart LR
  Input["PDF mẫu hoặc PDF local"] --> Limits["Kiểm loại và giới hạn"]
  Limits --> Parse["SHA-256 và tách trang"]
  Parse --> Text{"Có lớp văn bản?"}
  Text -->|Có| Chunks["Đoạn, trang, offset, phiên bản"]
  Text -->|Thiếu ở một hoặc nhiều trang| OCR["Cờ cần OCR"]
  Chunks --> Results["Tra cứu từ khóa · gợi ý UNVERIFIED"]
  Rules["Điều kiện demo đã duyệt thủ công"] --> Decision["Rule engine"]
```

Tệp PDF xử lý theo request, nội dung không trở thành lệnh thực thi hay điều kiện đã xác minh. Các rule synthetic của gói D được khai báo từ fixture, dẫn đến PDF mẫu trang 1. SmartReader có interface chờ tài liệu API và quyền dùng.

## Quyết định liên danh

```mermaid
flowchart LR
  Candidates["Doanh nghiệp gốc và ứng viên"] --> Permission["Consent, tư cách, đối tác rút"]
  Permission --> Groups["Duyệt tổ hợp có doanh nghiệp gốc"]
  Groups --> Eligibility{"Đủ điều kiện theo lịch và phạm vi?"}
  Eligibility -->|PASS| Rank["Xếp ít thành viên trước"]
  Eligibility -->|FAIL hoặc UNKNOWN| Exclude["Loại tổ hợp kèm lý do"]
  Rank --> Share["Tính Shapley trên tập đang xét"]
```

Resource availability và hợp đồng dùng khoảng nửa mở. Rule kiểm số lượng đã xác minh còn khả dụng trong từng đoạn, theo cách cộng gộp, từng thành viên hoặc phần việc. Các ca test xét độc lập Y+Z, tổ hợp thiếu hợp đồng tương tự của gói D.

## Quyết định kinh tế

```mermaid
flowchart LR
  Snapshot["Giả định chi phí, khối lượng, công suất"] --> Gates["Tư cách, giá sàn, khóa hoặc ép chọn"]
  Gates --> CP["CP-SAT · tối đa doanh thu trừ chi phí"]
  CP -->|Có nghiệm| Simulation["Mô phỏng tải, SLA và chi phí theo seed"]
  CP -->|Vô nghiệm hoặc chưa có nghiệm| Reason["Trạng thái bộ giải và lý do"]
  Simulation --> Compare["So sánh trước/sau và báo cáo"]
  Reason --> Compare
```

Các thuật toán nhận contract Pydantic, chạy độc lập với HTTP, database và AI provider. API điều phối baseline, kịch bản và kết quả. Điều chỉnh kinh tế chỉ chạy các hàm tính toán. Mô phỏng dùng công suất và phân phối giả định, cùng đơn vị và seed trong response.

## Vị trí mã

| Phần | Vị trí |
| --- | --- |
| Hợp đồng dùng chung, HTTP, môi trường chạy và giao diện | [Full-stack](../backend/full-stack/README.md) |
| PDF runtime trong package FastAPI, bộ sinh dataset tại `data/`, cấu hình thực nghiệm | [AI/ML](../backend/ai-ml/README.md) |
| Điều kiện, liên danh, Shapley, danh mục và mô phỏng trong package `bidnexus.decision` | [Optimization](../backend/optimization/README.md) |

Dependency khóa bằng uv và npm. Docker build chỉ lấy mã runtime và hai fixture synthetic. [ADR 0001](decisions/0001-modular-monolith.md), [API](API.md) và [data contracts](DATA_CONTRACTS.md) mô tả các ranh giới và hướng tích hợp tiếp.
