# Data contracts

[Models Pydantic](../backend/full-stack/backend/src/bidnexus/contracts/models.py) là schema trao đổi M0. Chúng chưa tạo bảng hoặc xác minh quan hệ qua database. Mọi bản ghi có `id: UUID` và `tenant_id: UUID`. UUID là tham chiếu khi cột dưới có hậu tố `_id`. Dấu `?` chỉ trường tùy chọn, `[]` chỉ danh sách có thể rỗng mặc định khi được ghi rõ.

## Kiểu dùng chung và nguồn gốc

- VND là số nguyên strict. Giá và chi phí không âm. Lợi nhuận và giá trị mục tiêu có dấu. Biên lợi nhuận tính trên doanh thu, lưu basis points nguyên từ 0 đến 9.999. Chuyển đổi và quy tắc làm tròn tại boundary.
- Datetime có timezone, lưu UTC khi ghi dữ liệu và hiển thị theo múi giờ người dùng. Khoảng thời gian nửa mở `[start,end)` với `start < end`. Tài nguyên chỉ cộng trong cùng đơn vị và thời đoạn tương thích.
- Trang đánh số từ 1. Offset là ký tự Unicode theo text trang, bắt đầu từ 0, kết thúc loại trừ. Hash SHA-256 viết bằng 64 ký tự hex thường. Tài liệu bất biến theo phiên bản.
- Provenance gồm source type, URL nếu có, thời điểm thu thập, phiên bản, checksum, quyền sử dụng, synthetic, verification status và seed cho nguồn synthetic. Tài liệu yêu cầu hash/version trùng với provenance. Hồ sơ nguồn, bằng chứng và kết quả thẩm định có trạng thái xác minh riêng. UNKNOWN phải giữ khi không đủ căn cứ.
- Xác định actor và tenant từ ngữ cảnh xác thực ở các milestone ghi dữ liệu. Từ chối tham chiếu không tồn tại, khác tenant hoặc hết consent ở lớp ứng dụng. Validator Pydantic kiểm schema, còn quyền truy cập và tính nhất quán xuyên bản ghi được xử lý ở service và tầng lưu trữ.

## Data dictionary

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
