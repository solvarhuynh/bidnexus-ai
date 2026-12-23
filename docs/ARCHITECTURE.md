# Kiến trúc

BidNexus AI chạy dưới dạng modular monolith. Ba workspace có mã riêng trong `backend/`: AI/ML, Decision Engine và Full-stack. FastAPI ghép chúng trong cùng tiến trình bằng dependency giữa các package. `backend/common/` chứa hợp đồng Pydantic mà các package cùng sử dụng. React nằm ở `frontend/web/` và Expo ở `frontend/app/`. PostgreSQL phục vụ readiness probe hiện tại.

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
| HTTP, môi trường chạy và giao diện | [Full-stack](../backend/full-stack/README.md), [Web](../frontend/web/), [Expo](../frontend/app/) |
| Hợp đồng dùng chung | [Common](../backend/common/src/bidnexus_common/models.py) |
| Bộ đọc PDF, bộ sinh dataset và cấu hình thực nghiệm | [PDF runtime](../backend/ai/src/bidnexus_ai/documents.py), [data/](../data/), [AI/ML](../backend/ai/README.md) |
| Điều kiện, liên danh, Shapley, danh mục và mô phỏng | [Mã quyết định](../backend/decision-engine/src/bidnexus_decision/), [Decision Engine](../backend/decision-engine/README.md) |

Dependency khóa bằng uv và npm. Docker build chỉ lấy mã runtime và hai fixture synthetic. Các phần API và data contracts bên dưới mô tả các ranh giới và hướng tích hợp tiếp.


## Quyết định kiến trúc · ADR 0001


**Trạng thái** Đã chấp nhận cho M0.

Một developer cần hiểu đường đi từ trình duyệt đến database và kiểm thử từng thuật toán độc lập. Chọn FastAPI modular monolith, PostgreSQL, React/Vite và một reverse proxy cùng origin. Backend giữ domain theo năng lực nghiệp vụ, với adapter tích hợp đặt tại ranh giới hạ tầng. Dùng integer VND, snapshot kịch bản và bằng chứng gắn phiên bản.

Cách này giữ startup, deployment và debug đơn giản, đồng thời yêu cầu kỷ luật về ranh giới module. Tách worker hoặc service khi có số đo về tải OCR, độ trễ hoặc nhu cầu cách ly. Quản lý dependency bằng uv và npm lockfile. Tạo migration đầu tiên khi milestone có thực thể cần lưu.


## Hợp đồng API

### Đã triển khai

| Method và path | Response |
| --- | --- |
| GET `/health` | 200 `{"status":"ok"}` |
| GET `/ready` | 200 `{"status":"ready","database":"ok"}` hoặc 503 với `status=not_ready` và `database=not_configured/unavailable` |

Probe dùng cho môi trường nội bộ và phản hồi không chứa định danh DB hay lỗi driver. Xem OpenAPI hiện hành qua backend `/docs`.

### API prototype synthetic

| Method và path | Đầu vào và đầu ra |
| --- | --- |
| GET `/api/v1/demo` | Metadata dataset, tham số mặc định, gói A/B/C, doanh nghiệp X/Y/Z, điều kiện gói D và trang bằng chứng PDF. |
| POST `/api/v1/demo/recalculate` | JSON `ScenarioControls`. Trả ID, thời điểm, phiên bản dataset, phương án cơ sở và kịch bản, trạng thái solver, lý do, liên danh, Fair Share, mô phỏng và thời gian xử lý. |
| GET `/api/v1/demo/documents/sample` | Tải PDF mẫu synthetic của gói D. |
| GET `/api/v1/demo/documents/sample-analysis` | Phân tích PDF mẫu. Có thể truyền `query` tối đa 200 ký tự. |
| POST `/api/v1/demo/documents/analyze` | `multipart/form-data` với `file` PDF tối đa 5 MiB và trường `query` tùy chọn. Trả hash, phiên bản, trang, đoạn, gợi ý chưa xác minh và cờ OCR. |

Lấy `defaults` từ `GET /api/v1/demo` rồi chỉnh trường cần thử. `cost_deltas_vnd` dùng VND nguyên, `minimum_margin_bps` và `workload_bps` dùng điểm cơ bản, với `10000` là 100%. `locked_ids` giữ trạng thái chọn của phương án cơ sở, `forced_ids` yêu cầu chọn và `withdrawn_ids` loại ứng viên. Kịch bản hợp lệ nhưng vô nghiệm trả HTTP 200 với trạng thái `INFEASIBLE`. Dữ liệu điều khiển sai trả 422. Lỗi upload được phân biệt theo loại, giới hạn, thời gian và tình trạng parser. Dữ liệu demo và kết quả xử lý nằm trong request/response hoặc phiên xem hiện tại.

### Thiết kế API nghiệp vụ có lưu trữ

Các route dưới đây dự kiến theo prefix `/api/v1`. Kiểu sử dụng các contract trong [data contracts](ARCHITECTURE.md#data-contracts). Các payload command chi tiết sẽ được xác nhận trong milestone sở hữu trước khi đăng ký route.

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


## Data contracts

[Models Pydantic](../backend/common/src/bidnexus_common/models.py) là schema trao đổi M0. Chúng chưa tạo bảng hoặc xác minh quan hệ qua database. Mọi bản ghi có `id: UUID` và `tenant_id: UUID`. UUID là tham chiếu khi cột dưới có hậu tố `_id`. Dấu `?` chỉ trường tùy chọn, `[]` chỉ danh sách có thể rỗng mặc định khi được ghi rõ.

### Kiểu dùng chung và nguồn gốc

- VND là số nguyên strict. Giá và chi phí không âm. Lợi nhuận và giá trị mục tiêu có dấu. Biên lợi nhuận tính trên doanh thu, lưu basis points nguyên từ 0 đến 9.999. Chuyển đổi và quy tắc làm tròn tại boundary.
- Datetime có timezone, lưu UTC khi ghi dữ liệu và hiển thị theo múi giờ người dùng. Khoảng thời gian nửa mở `[start,end)` với `start < end`. Tài nguyên chỉ cộng trong cùng đơn vị và thời đoạn tương thích.
- Trang đánh số từ 1. Offset là ký tự Unicode theo text trang, bắt đầu từ 0, kết thúc loại trừ. Hash SHA-256 viết bằng 64 ký tự hex thường. Tài liệu bất biến theo phiên bản.
- Provenance gồm source type, URL nếu có, thời điểm thu thập, phiên bản, checksum, quyền sử dụng, synthetic, verification status và seed cho nguồn synthetic. Tài liệu yêu cầu hash/version trùng với provenance. Hồ sơ nguồn, bằng chứng và kết quả thẩm định có trạng thái xác minh riêng. UNKNOWN phải giữ khi không đủ căn cứ.
- Xác định actor và tenant từ ngữ cảnh xác thực ở các milestone ghi dữ liệu. Từ chối tham chiếu không tồn tại, khác tenant hoặc hết consent ở lớp ứng dụng. Validator Pydantic kiểm schema, còn quyền truy cập và tính nhất quán xuyên bản ghi được xử lý ở service và tầng lưu trữ.

### Data dictionary

| Entity | Trường ngoài ID và tenant | Quan hệ, nguồn và lỗi cần kiểm |
| --- | --- | --- |
| Tender | title, notice_id?, deadline?, provenance | Nguồn mở hoặc có phép. Kiểm notice/phiên bản khi ingest trùng. |
| TenderDocument | tender_id, version:int+, file_hash, provenance | Thuộc Tender. Hash/version khớp provenance. File lỗi, sai loại, nhầm phiên bản bị từ chối lúc ingest. |
| DocumentPage | document_id, page_number:int+, text | Thuộc một phiên bản. Cặp document/trang duy nhất. Trang rỗng cần xác minh khi dùng làm nguồn. |
| DocumentChunk | page_id, text, start_offset:int≥0, end_offset:int+ | Offset theo trang. Kiểm vượt biên và text không khớp. |
| Evidence | document_id, page_id, chunk_id?, excerpt, verification_status | Trang/đoạn phải thuộc đúng tài liệu và khớp trích dẫn. |
| Requirement | tender_id, evidence_ids, label, mandatory:bool, scope?, verification_status | Có ít nhất một nguồn. Scope aggregate/per-member/per-work-share, thiếu scope cần xác minh. Toán tử/ngưỡng gắn theo rule schema của M4. |
| EligibilityResult | tender_id, subject_type, subject_id, status, rule_version, explanation_ids | Subject là Company hoặc Consortium. Có lý do và rule version. UNKNOWN khi nguồn thiếu hoặc chưa xác minh. |
| Company | name, provenance | Chủ hồ sơ có quyền. Kiểm trùng định danh khi tích hợp. |
| CompanyCapability | company_id, kind, description, provenance, validity? | Bao gồm chứng chỉ, kinh nghiệm, hợp đồng tương tự. Kiểm chứng từ và hết hạn. |
| ResourceAvailability | company_id, resource_key, amount:int≥0, unit, window, provenance | Đơn vị person/person_hour/equipment_unit. Kiểm lịch và đơn vị. |
| ExistingContract | company_id, title, window, provenance | Dữ liệu vận hành, dùng xác định phần công suất đã cam kết. |
| Consent | company_id, recipient_tenant_id, purpose, shared_fields, window, granted_by, revoked_at? | Từ chối ngoài phạm vi, đã thu hồi hoặc quá hạn. Quyền ở thời điểm xử lý. |
| Consortium | tender_id, status | DRAFT/PROPOSED/COMMITTED. Kiểm trùng tư cách theo gói hoặc lô và ràng buộc HSMT. |
| ConsortiumMember | consortium_id, company_id, consent_id?, work_share | Kiểm consent khi chia sẻ và phạm vi phần việc. Thành viên thuộc tổ hợp một lần. |
| Scenario | name | Nguồn là workspace và actor tạo. Container của các phiên bản. |
| ScenarioVersion | scenario_id, version:int+, previous_version_id?, created_at, created_by, tender_ids, forced_tender_ids[], minimum_margin_bps, provenance | Snapshot bất biến, phiên bản trước cùng Scenario. Danh sách ép chọn nằm trong danh sách gói. |
| SimulationResult | scenario_version_id, model_version, seed:int, cost_vnd, shortage_person_hours:int≥0, explanation_ids[] | Lưu giả định và kết quả theo snapshot. Không gán xác suất thắng từ mô phỏng. |
| OptimizationResult | scenario_version_id, solver_version, status, selected_tender_ids[], objective_vnd?, explanation_ids[] | Giá trị chỉ có với OPTIMAL/FEASIBLE. INFEASIBLE/UNKNOWN/MODEL_INVALID không có danh mục. |
| DecisionExplanation | code, summary, evidence_ids[], requirement_ids[] | Dẫn nguồn từ rule, solver hoặc mô phỏng. Kiểm quan hệ nguồn. |
| Approval | scenario_version_id, reviewer_id, decision, decided_at, reason? | Duyệt/từ chối phiên bản cụ thể, kiểm quyền và version hiện tại. |
| AuditEvent | actor_id, occurred_at, action, resource_type, resource_id, previous_version_id?, new_version_id? | Nguồn từ thao tác hệ thống, append-only. Lược bỏ dữ liệu nhạy cảm và bí mật. |

Tên dimension, toán tử, khóa idempotency, ràng buộc duy nhất và indexes sẽ được cụ thể hóa cùng migration trong milestone sử dụng.
