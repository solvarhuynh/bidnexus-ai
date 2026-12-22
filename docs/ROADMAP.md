# Lộ trình

Các mốc dưới đây mô tả điều kiện hoàn thiện nghiệp vụ với dữ liệu được phép. Prototype synthetic đã triển khai sớm một phần M2 và M4–M9 để kiểm thử luồng end-to-end. Mỗi mốc tiếp tục khi người dùng giao. [PROGRESS.md](PROGRESS.md) ghi tình trạng và bằng chứng.

| Mốc | Mục tiêu và điều kiện trước | Phạm vi và đầu ra kỹ thuật | Kiểm thử và điều kiện hoàn thành |
| --- | --- | --- | --- |
| M0 · Foundation & Architecture | Tạo nền từ proposal và repo ban đầu. | Modular monolith, shell, Compose, contracts, docs, fixture, CI. | FastAPI chạy; probe tách liveness và readiness; frontend gọi backend thật; Compose, lint/test/build và smoke được xác minh. |
| M1 · Data Collection & Dataset Audit | M0 được duyệt và có quyền truy cập nguồn. | Manifest, audit quyền, hồ sơ được phép, công ty synthetic, nhãn và split theo hồ sơ. | Kiểm hash, phiên bản, quyền, dữ liệu riêng, seed và leakage. Báo số lượng thật cùng phần còn thiếu. |
| M2 · Document Intelligence & OCR | Có bộ tài liệu được phép từ M1. | Ingest PDF, adapter SmartReader/parser, trang và đoạn có lineage, quyền tệp. | Ca scan, bảng, trùng file, timeout và lỗi OCR. Mở được bằng chứng đúng trang. |
| M3 · Clause Classification & Hybrid RAG | M2 và tập nhãn/split đã kiểm. | Baseline phân loại, PhoBERT, BM25+BGE-M3+reranker, extraction schema và xác minh. | So sánh baseline trên split cố định, kiểm trích dẫn và trường hợp chưa đủ bằng chứng. |
| M4 · Company Capacity & Eligibility Engine | Có điều khoản xác minh từ M3. | Hồ sơ năng lực, hợp đồng đang chạy, lịch khả dụng, rule versioning. | PASS/FAIL/UNKNOWN theo ca biên, điều kiện thiếu và công suất theo kỳ. |
| M5 · Consortium Builder & Fair Share | Rule engine M4 và mô hình consent. | Tổ hợp theo phạm vi điều khoản, trùng tư cách, xung đột lịch, Shapley theo nhóm. | Ca 02–03 và quyền truy cập, đổi đối tác, tổng đóng góp và tính đối xứng. |
| M6 · Economic Decision Engine | Đầu vào đủ điều kiện từ M4/M5. | CP-SAT chọn danh mục, giá sàn, giới hạn tài nguyên, giải thích và status. | Ca 01/04, đối chiếu brute force nhỏ và greedy, không vi phạm hard constraint. |
| M7 · Operational Digital Twin | M6 và đầu vào có giả định/nguồn vận hành. | Mô phỏng nguồn lực, chi phí, SLA, biến động và đối tác rút. | Seed tái lập, độ nhạy và kiểm lại lịch, chi phí, năng lực. |
| M8 · Live Control Center | M5–M7 có contract tích hợp. | What-if, khóa/ép chọn, snapshot, trước/sau, duyệt và undo. | Kiểm ghi đồng thời, version cũ, retry, audit và đo p95 khi tính lại. |
| M9 · Bid Execution & Export | M8 duyệt được snapshot. | Checklist, dự toán, phân công, dẫn nguồn, báo cáo rủi ro, DOCX/XLSX. | Kiểm quyền xuất, dữ liệu và citation đúng phiên bản đã duyệt. |
| M10 · Integration, Evaluation & Security | M2–M9 chạy được. | End-to-end, đánh giá AI, solver và hardening, benchmark có nguồn. | Kiểm tenant/RBAC, file upload, lỗi provider, log, các ca demo và chỉ số thực đo. |
| M11 · Deployment & Hackathon Demo | M10 qua nghiệm thu và có quyền môi trường. | Triển khai, runbook, kịch bản bảy bước và phương án khôi phục. | Smoke thực tế, demo tính lại từ input và xác nhận số đo/giới hạn. |
