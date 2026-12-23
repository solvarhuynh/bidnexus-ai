# AI/ML

**Phụ trách** Người khởi tạo repository.

Workspace AI/ML sở hữu bộ đọc PDF, tìm bằng chứng, đề xuất điều khoản và quy trình đánh giá. API workspace gọi [bộ đọc PDF](src/bidnexus_ai/documents.py) để lấy checksum, văn bản theo trang, đoạn có offset và cờ OCR. Baseline dùng pypdf, từ khóa và mẫu trích xuất có cấu trúc. Gợi ý giữ `UNVERIFIED` cho tới khi người dùng xác minh hoặc sửa từ đúng trang nguồn.

Full-stack lưu PDF, điều khoản và lịch sử xác minh theo từng gói, phiên bản hồ sơ và revision điều khoản. API kịch bản đọc điều khoản từ đúng bản ghi, rồi bàn giao [contract dùng chung](../common/src/bidnexus_common/requirements.py) cho Decision Engine. Trang thiếu lớp văn bản cần OCR. Điều khoản bắt buộc chưa xác minh hoặc chưa có quy tắc đánh giá chặn lựa chọn. [API và luồng hồ sơ](../../docs/ARCHITECTURE.md#luồng-tender-và-requirement)

Pilot bắt đầu bằng HSMT được cấp quyền và nhãn độc lập theo trang. `OCRProvider` là điểm tích hợp OCR. SmartReader, SmartBot, PhoBERT, BM25, BGE và reranker là các phương án đánh giá khi có dữ liệu và quyền phù hợp. So với baseline trên cùng split theo tender. Dùng [schema run manifest](configs/experiment.schema.json) để gắn commit, seed, phiên bản hồ sơ, split và cấu hình. Lưu model, index và kết quả nặng ngoài Git. [Kế hoạch đánh giá](../../docs/DEVELOPMENT.md#đánh-giá)

Chạy `uv run --locked --all-packages pytest ai/tests` từ `backend/` để kiểm parser, PDF mẫu và hợp đồng điều khoản. [Kiểm thử trích xuất](tests/test_requirements.py)
