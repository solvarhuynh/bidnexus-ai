# Kiến trúc BidNexus AI

## Phạm vi hiện tại

BidNexus AI là một modular monolith cho quy trình hỗ trợ quyết định đấu thầu. Một tiến trình FastAPI kết nối ba workspace Python (`ai/`, `decision/`, `product/api/`) với hợp đồng chung `contracts/`, web React và ứng dụng Expo. Luồng nghiệp vụ hiện tại là:

```text
PDF tender
  -> page extraction and source evidence
  -> verified requirements and weekly remaining capacity
  -> independent/consortium alternatives
  -> operational simulation, eligibility and cost
  -> unified portfolio optimization
  -> versioned scenario comparison
  -> approval
  -> DOCX decision package
```

Các PDF và kết quả synthetic được gắn nhãn rõ ràng. LLM hoặc bộ trích xuất chỉ tạo gợi ý. Điều kiện bắt buộc chưa xác minh vẫn chặn trạng thái sẵn sàng, và engine không xem gợi ý đó là quyết định cuối cùng.

## Ranh giới module

```mermaid
flowchart LR
  Browser[React web] --> API[FastAPI modular monolith]
  Mobile[Expo app] --> API
  API --> AI[ai/\nPDF, pages, evidence]
  API --> Common[contracts/\nPydantic contracts]
  API --> Decision[decision/\neligibility, operations, portfolio]
  API --> Store[Workspace store\nPostgreSQL or local SQLite]
  Decision --> Common
  AI --> Common
```

Màn "Rủi ro danh mục" đi theo đường riêng: `opportunities.py` đọc khối `risk` giả định trong fixture, gọi `bidnexus_decision.overbooking` hai lần (nộp vừa sức và chấp nhận rủi ro α) rồi trả số đo trên kịch bản độc lập. Nó không ghi vào workspace store. Cờ điều khoản hạn chế đọc điều khoản của hồ sơ trong phiên và không thay đổi trạng thái xác minh.

| Workspace | Trách nhiệm | Điểm vào chính |
| --- | --- | --- |
| `ai/` · Thành viên 1 | Đọc PDF theo trang, checksum, trích xuất conservative requirement, cờ OCR và nguồn evidence. Kiểm trích dẫn LLM, cờ hạn chế, P(win). | `bidnexus_ai.documents`, `restrictive`, `extraction`, `win_model` |
| `decision/` · Thành viên 2 | Rule eligibility, capacity theo tuần, consortium alternatives, cost, simulation và CP-SAT portfolio. | `bidnexus_decision.operations`, `portfolio`, `overbooking`, `simulation` |
| `product/api/` · Thành viên 3 | HTTP boundary, workspace session/store, tender and scenario routes, approval và DOCX export. | `bidnexus_api.main` |
| `contracts/` · dùng chung | Schema dùng chung cho contract, requirement và verification status. | `bidnexus_contracts.models`, `requirements` |

Frontend chỉ gọi API. Fixture A/B/C và X/Y/Z vẫn được giữ cho regression demo, còn workflow upload dùng record của tender vừa nạp và verified requirements tương ứng.

## Quyết định kiến trúc

FastAPI ghép các package trong cùng tiến trình. AI và Decision Engine dùng contract chung và có test độc lập. Web và API đi qua cùng origin để giữ phiên workspace. PostgreSQL phục vụ Compose và SQLite phục vụ phát triển local. Lưu trang nguồn và snapshot theo phiên bản để truy lại từng quyết định. Đánh giá tách worker khi tải OCR hoặc nhu cầu cách ly đòi hỏi.

## Persistence và session

`WorkspaceDatabase` lưu record theo `(workspace_id, kind, key)` với revision CAS. Tender record giữ document versions, requirement history và review history. PDF bytes và page evidence nằm ở record liên quan. Scenario snapshot lưu input ban đầu, effective input sau xử lý khóa, verified requirement snapshot, what-if, result, comparison, actor, thời gian, trạng thái và approval history.

Khi có `POSTGRES_PASSWORD`, `main.py` dùng PostgreSQL engine. Khi chạy local bằng uv không có PostgreSQL, app tự tạo SQLite tại `WORKSPACE_DB_PATH`, mặc định `artifacts/bidnexus-workspace.sqlite3`. Cookie HTTP-only tạo workspace session và được giới hạn theo cùng host.

Workspace mở cho host local (`localhost`, `127.0.0.1`, `::1`). Trong bản tích hợp, cấu hình public demo bỏ qua khởi tạo workspace database và các route workspace trả `WORKSPACE_LOCAL_ONLY`. Bản đã triển khai trên Modal phục vụ demo synthetic. Trước khi triển khai workspace dùng chung cần bổ sung xác thực, phân quyền tenant, định danh người thực hiện thao tác, chính sách lưu giữ và migration database.

## Luồng tender và requirement

`POST /api/v1/demo/workspace/tenders` nhận PDF, giới hạn file và thời gian đọc, tạo checksum, version, page records và requirement suggestions. `POST /sample` tạo PDF synthetic có threshold cấu hình để tái hiện acceptance test. Mỗi requirement giữ tender ID, document ID/version, page number, evidence text, type, operator, threshold, unit, mandatory, applicability, work share, verification status, actor, timestamp và requirement version.

`POST /{tender_id}/requirements/{req_id}/verify` tạo revision mới thay vì sửa lịch sử. Evidence phải tồn tại trên page đã khai báo. `POST /{tender_id}/review` chỉ hoàn tất khi không cần OCR, có mandatory requirement và mọi mandatory requirement đã được verify. Scenario calculation đọc đúng tender IDs trong request và snapshot các requirement trước khi gọi decision engine.

## Luồng quyết định

`DecisionInput` nhận companies, weekly capacity, existing commitments, cost coefficients, tenders, minimum margin, budget và forced/excluded/withdrawn/locked IDs. Operations adapter tính các bước theo thứ tự:

1. Trừ commitments theo công ty, tuần và loại tài nguyên.
2. Tạo phương án độc lập và liên danh đã khai, kiểm consent và phân bổ phần việc.
3. Mô phỏng nhu cầu người và thiết bị theo tuần, đối chiếu điều khoản đã xác minh và SLA. Điều khoản bắt buộc `UNKNOWN` hoặc review chưa hoàn tất chặn lựa chọn.
4. Tính chi phí, giá sàn và lợi nhuận theo định mức. Lưu phân vị chi phí để giải thích rủi ro.
5. Đưa chi phí danh nghĩa và nhu cầu của phương án đủ điều kiện vào CP-SAT. Mỗi gói có tối đa một phương án được chọn.
6. Trả trạng thái bộ giải, lý do chọn hoặc loại, lịch, thiếu hụt, dự toán và thời gian tính.

`locked_ids` được chuyển thành forced hoặc excluded theo baseline khả thi trước đó. Thay đổi what-if chỉ là effective input của scenario hiện tại và không sửa PDF hay verified requirement gốc.

## Scenario, approval và export

`POST /api/v1/demo/workspace/scenarios` tạo version 1 hoặc version tiếp theo với CAS trên scenario head. Mỗi lần recalculate là snapshot mới. `POST /scenarios/{id}/{version}/undo` tạo version mới từ snapshot cũ và giữ toàn bộ lịch sử. Approval chuyển `CALCULATED`/`DRAFT` sang `PENDING_APPROVAL`, rồi `APPROVED` hoặc `REJECTED`. Chỉ version `APPROVED` có thể tải `GET /scenarios/{id}/{version}/export`.

DOCX dùng cho bàn giao nội bộ. Tệp đọc trực tiếp snapshot đã duyệt, gồm thông tin nguồn, điều khoản, giả định what-if, lịch, dự toán, phương án và lịch sử phê duyệt. Tệp còn chứa định mức và giả định của các doanh nghiệp trong kịch bản. Việc nộp hồ sơ thuộc người có thẩm quyền.

## API workspace chính

| Method | Path | Mục đích |
| --- | --- | --- |
| `GET` | `/api/v1/demo/workspace/session` | Tạo hoặc đọc local workspace cookie. |
| `GET` | `/api/v1/demo/workspace/tenders` | Liệt kê nhiều tender trong session. |
| `POST` | `/api/v1/demo/workspace/tenders` | Upload PDF và tạo tender version 1. |
| `POST` | `/api/v1/demo/workspace/tenders/sample` | Tạo synthetic PDF với threshold staff. |
| `GET` | `/api/v1/demo/workspace/tenders/{id}` | Đọc pages, requirements và history. |
| `POST` | `/api/v1/demo/workspace/tenders/{id}/documents` | Nạp phiên bản PDF mới của cùng gói. |
| `GET` | `/api/v1/demo/workspace/tenders/{id}/documents/{version}/pdf` | Mở PDF gốc theo phiên bản. |
| `POST` | `/api/v1/demo/workspace/tenders/{id}/requirements` | Bổ sung điều khoản có bằng chứng trên trang. |
| `POST` | `/api/v1/demo/workspace/tenders/{id}/requirements/{req}/verify` | Xác minh một requirement. |
| `POST` | `/api/v1/demo/workspace/tenders/{id}/review` | Đóng review cho document version. |
| `POST` | `/api/v1/demo/workspace/scenarios` | Tính baseline hoặc scenario version mới. |
| `GET` | `/api/v1/demo/workspace/scenarios` | Liệt kê kịch bản của phiên làm việc. |
| `GET` | `/api/v1/demo/workspace/scenarios/{id}` | Liệt kê các phiên bản của một kịch bản. |
| `GET` | `/api/v1/demo/workspace/scenarios/{id}/{version}` | Đọc immutable snapshot. |
| `POST` | `/api/v1/demo/workspace/scenarios/{id}/{version}/approval` | Submit, approve hoặc reject. |
| `POST` | `/api/v1/demo/workspace/scenarios/{id}/{version}/undo` | Tạo draft từ version cũ. |
| `GET` | `/api/v1/demo/workspace/scenarios/{id}/{version}/export` | Tải DOCX sau approval. |

Hai route đọc cho màn rủi ro và một route kiểm điều khoản:

| Method | Path | Mục đích |
| --- | --- | --- |
| `GET` | `/api/v1/demo/opportunities/defaults` | Khối `risk` giả định và giá trị mặc định của các thanh trượt. |
| `POST` | `/api/v1/demo/opportunities/plan` | So sánh nộp vừa sức với overbooking theo số người, α, người dự phòng và mức lệch P(win). |
| `POST` | `/api/v1/demo/workspace/tenders/{id}/restrictive-check` | Gắn cờ điều khoản có thể hạn chế cạnh tranh, soạn nháp đề nghị làm rõ. Chỉ đọc. |

Các route demo synthetic cũ tại `/api/v1/demo` vẫn tồn tại cho regression và smoke test. Chúng không thay thế workflow workspace.

## Data contract và nguyên tắc

- Integer VND được dùng cho cost, revenue, floor price và profit. Margin dùng basis points.
- Datetime lưu timezone và snapshot UTC. Trang PDF bắt đầu từ 1, evidence phải cùng document version.
- Requirement `UNVERIFIED`, thiếu evidence, cần OCR hoặc không được engine hỗ trợ không được xem là hard PASS.
- Nội dung tính, điều khoản và đầu vào của snapshot được giữ nguyên. Approval bổ sung trạng thái và sự kiện cho đúng phiên bản. Update cạnh tranh trả `409`.
- Consent, work share, weekly resource và partner withdrawal phải được truyền vào cùng lần solve. Withdrawal chỉ vô hiệu hóa alternatives liên quan rồi solve lại toàn portfolio.
- Shapley là phân tích đóng góp để hỗ trợ đàm phán, không tự động là phân bổ tiền thực tế.
- Synthetic data không phải benchmark AI, không đại diện dữ liệu VNPT và không được dùng để tuyên bố ROI.

## Kiểm thử và tiến hóa

Python chạy bằng `uv run --all-packages pytest -q` từ gốc repo. Web chạy `npm run lint`, `npm run typecheck` và `npm run build` từ `product/web`. Integration test phải đi qua TestClient hoặc browser từ upload tới export. Khi có dữ liệu thật và quyền sử dụng, bổ sung migration cho schema production, authentication/tenant isolation, OCR provider và evaluation manifest. Không chuyển sang microservices trước khi có số đo tải hoặc yêu cầu cách ly rõ ràng.
