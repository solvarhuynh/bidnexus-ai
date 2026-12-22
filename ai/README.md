# AI/ML

**Phụ trách** Người khởi tạo repository.

Phạm vi theo mục 11.1 của proposal gồm dữ liệu và nhãn, SmartReader/OCR, PhoBERT, BM25 và BGE cho hybrid RAG/rerank, SmartBot, trích xuất có bằng chứng và benchmark. Đầu vào là HSMT có quyền sử dụng, manifest và nhãn. Đầu ra dự kiến gồm trang, đoạn, điều khoản và bằng chứng có provenance, trạng thái xác minh và kết quả đánh giá theo split.

Dùng [schema run manifest](configs/experiment.schema.json) để gắn mã lần chạy với commit, seed, phiên bản tài liệu, split và cấu hình. Tạo preprocessing, training, evaluation hoặc inference khi có lệnh chạy thực tế ở M2/M3. Lưu model, index và kết quả nặng ngoài Git. M0 hiện có schema, chưa có lệnh train hoặc benchmark riêng.

Prototype có [bộ đọc PDF](../backend/src/bidnexus/documents.py) theo trang bằng pypdf, đoạn văn giữ offset theo trang, gợi ý từ khóa tiếng Việt và tiếng Anh, tra cứu theo số từ khớp và nhận diện trang cần OCR. Gợi ý giữ trạng thái `UNVERIFIED`. Bản demo đọc PDF trong bộ nhớ, giới hạn dung lượng và thời gian xử lý, trả bằng chứng trong cùng yêu cầu. `OCRProvider` định nghĩa interface cho adapter khi có tài liệu API và quyền sử dụng. Mẫu PDF gói D được tạo cục bộ bằng nội dung giả lập. Xem [kiểm thử PDF](../backend/tests/unit/test_documents.py), [endpoint và contract](../docs/ARCHITECTURE.md#hợp-đồng-api) và [cách tạo dữ liệu](../data/README.md).

Phối hợp với [Decision Engine](../decision-engine/README.md) để bàn giao điều khoản cần dùng trong rule engine và với [Full-stack](../backend/README.md) để tích hợp ingest, xác minh và hiển thị bằng chứng. Phạm vi và tiêu chí M1–M3 nằm trong [lộ trình](../docs/PROGRESS.md#lộ-trình), [kế hoạch dữ liệu](../docs/DEVELOPMENT.md#dữ-liệu-và-quyền-sử-dụng) và [đánh giá](../docs/DEVELOPMENT.md#đánh-giá).
