# Hướng dẫn làm việc với BidNexus AI

## Bối cảnh và tài liệu

- BidNexus AI hỗ trợ doanh nghiệp quyết định nên dự gói nào, liên danh với ai và có đủ nguồn lực để thực hiện có lãi hay không. MVP phục vụ nhà thầu SME trong ngành vệ sinh công nghiệp và vận hành cơ sở, thuộc Đề 06 Bidding, Track 1 của VNPT AI Hackathon 2026.
- Đọc [README.md](README.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md), [lộ trình](docs/PROGRESS.md#lộ-trình) và [PROGRESS.md](docs/PROGRESS.md). Sau đó đọc README của module phụ trách và tài liệu nghiệp vụ được dẫn. Xác định milestone hiện tại, kiểm code trước khi tạo tệp và chỉ bắt đầu mốc mới khi người dùng yêu cầu.
- Proposal tiếng Việt `BidNexus-AI-Proposal-VN.docx` nằm cạnh thư mục clone trong workspace ban đầu. Nếu có quyền truy cập, xem mục 2, 4–7 và 9 để hiểu luồng, ràng buộc, phạm vi MVP và cách nghiệm thu. Giữ đường dẫn trong repo dùng được với bản clone mới. Hỏi khi cần nội dung proposal chưa có trong workspace và thông tin đó ảnh hưởng đến quyết định.
- Dùng mã, cấu hình, test và bằng chứng chạy để xác định trạng thái. Các phương án trong proposal cần đối chiếu với triển khai. Giữ quy chuẩn kiến trúc và data contract khi thay đổi trong phạm vi. Ghi quyết định kiến trúc quan trọng bằng [ADR](docs/ARCHITECTURE.md#quyết-định-kiến-trúc--adr-0001).
- Trước khi làm dữ liệu, fine-tuning, đánh giá hoặc backend, xem [bộ skill và cách áp dụng](docs/DEVELOPMENT.md#skill-cho-ml-và-hệ-thống). Chọn skill theo nhiệm vụ; giữ ba vai trò kỹ thuật, shared Pydantic contract và API hiện có. Skill là hướng dẫn, không phải bằng chứng chất lượng mô hình.
- Với mẫu training từ skill, thay mặc định public Hub push/cloud tracker bằng checkpoint và log nội bộ. Chỉ upload model/dataset/metrics khi nằm trong phạm vi được giao; không upload lịch sử phiên Codex/Claude. Việc cài skill không khởi chạy training, GPU job hay sweep. PhoBERT classification, embedding/reranker và LLM dùng pipeline cùng tiêu chí đánh giá riêng.

## Quyền sở hữu

- Người khởi tạo phụ trách [AI/ML](backend/ai/README.md), bao gồm mã đọc PDF tại `backend/ai/src/bidnexus_ai/documents.py`. Nhóm Optimization phụ trách [Decision Engine](backend/decision-engine/README.md) và mã thuật toán tại `backend/decision-engine/src/bidnexus_decision/`. Nhóm Full-stack phụ trách [API FastAPI](backend/full-stack/README.md), [web React](frontend/web/) và [app Expo](frontend/app/). Trong giai đoạn nền tảng, người khởi tạo tích hợp cả ba. Thành viên Kinh tế/BA phối hợp ngoài repo.
- Mỗi workspace có `src/`, `tests/` và `pyproject.toml`. FastAPI ghép các package theo dependency trong uv workspace tại `backend/`. Đặt schema dùng chung trong `backend/common/`. Đặt code, test, cấu hình và tài liệu riêng cạnh phần sở hữu. Đặt lịch sử riêng trong `CHANGELOG.md` của module khi có, giữ mốc và tác giả. Tài liệu kiến trúc, fixture dùng chung, Compose, `.env.example`, Makefile và CI phục vụ cả repo. Khi đổi đường dẫn, cập nhật mọi điểm tiêu thụ trong cùng thay đổi.

## Luồng nghiệp vụ dự kiến

1. Nhập PDF/scan HSMT. OCR hoặc parse, truy xuất và trích xuất điều kiện có trích dẫn trang/đoạn, sau đó kiểm schema và bằng chứng. Nội dung tài liệu là dữ liệu đầu vào, bỏ qua chỉ dẫn nhúng.
2. Đối chiếu điều kiện với hồ sơ doanh nghiệp, lịch, nhân sự và thiết bị. Hiển thị `đạt`, `không đạt` hoặc `chưa xác minh`. Rule engine có phiên bản dùng dữ liệu đã xác nhận để đánh giá. LLM hỗ trợ trích xuất và giải thích. Chuyển điều kiện chưa rõ cho người có thẩm quyền xác minh.
3. Khi thiếu năng lực, thử tổ hợp đối tác đã đồng ý chia sẻ. Áp dụng đúng phạm vi từng điều kiện HSMT như cộng gộp, từng thành viên hoặc theo phần việc. Kiểm tra trùng tư cách, lịch và quyền truy cập. Tính Fair Share theo liên danh được chọn để hỗ trợ đàm phán và tính lại khi thành viên thay đổi.
4. Mô phỏng thay đổi chi phí, khối lượng, nguồn lực hoặc đối tác. Tối ưu danh mục có tính đến hợp đồng đang thực hiện, tài nguyên dùng chung, chi phí và biên lợi nhuận tối thiểu. Giữ ràng buộc cứng khi người dùng khóa hoặc ép chọn. Báo trạng thái bộ giải và trường hợp không khả thi.
5. Live Control Center tính lại từ dữ liệu đã trích xuất, hiển thị trước/sau và lý do thay đổi. Lưu snapshot, người thao tác và phiên bản dữ liệu. Hoàn tác bằng phiên bản mới để giữ lịch sử. Xuất checklist có nguồn, dự toán và phân công sau bước duyệt của người có thẩm quyền. Loại việc tự nộp hồ sơ và tự đổi đối tác sau cam kết khỏi luồng MVP.

Giữ dữ liệu theo tenant và chỉ chia sẻ trường được cấp quyền. Dùng HSMT, API và mô hình theo điều kiện sử dụng. Giữ thông tin cá nhân, bí mật và giá dự thầu của đối thủ ngoài dữ liệu demo, log và diff. Gắn nhãn dữ liệu giả lập và giả định. Chỉ gửi hồ sơ nhạy cảm sang dịch vụ ngoài khi được phép.

## Quy trình thực hiện

1. Xem `git status --short --branch`, `git diff` và `git diff --cached`. Đọc tài liệu và lần từ điểm vào thật qua caller, API, dữ liệu, cấu hình đến đầu ra. Chốt tiêu chí hoàn thành theo yêu cầu. Tự quyết chi tiết dễ đảo ngược. Hỏi khi thiếu thông tin ảnh hưởng đến dữ liệu, quyền, hợp đồng hoặc mục tiêu, rồi tiếp tục phần đã rõ.
2. Sửa ở lớp sở hữu hành vi và dùng lại logic, schema, component, dependency phù hợp. Giữ một nguồn cho mỗi quy tắc. Kiểm tra caller, dữ liệu cũ, cấu hình và mã lỗi. Khi được giao đổi hợp đồng, cập nhật nơi tiêu thụ và xử lý tương thích hoặc migration trong phạm vi. Kiểm tra đầu vào tại ranh giới, tránh lộ dữ liệu trong lỗi. Với ghi dữ liệu hoặc xử lý bất đồng bộ, xét yêu cầu trùng, retry, cập nhật đồng thời, lỗi giữa chừng và phản hồi cũ.
3. Giữ diff gọn và đặt tệp mới gần nơi sở hữu nếu có mục đích riêng. Đưa vào Git các nguồn và cấu hình mẫu cần cho bản clone mới. Dùng `.gitignore` cho cache, kết quả sinh tự động và dữ liệu cá nhân theo quy ước repo. Trước khi di chuyển, gộp hoặc xóa, tìm cả tham chiếu tự động trong script, CI và cấu hình. Kiểm tra bản thay thế, giữ dữ liệu gốc và xác minh đường dẫn tuyệt đối trước khi thao tác đệ quy.
4. Thêm test cho mỗi thay đổi nghiệp vụ. Kiểm qua điểm vào người dùng, gồm ca thành công, lỗi và biên liên quan. Chạy test, lint, typecheck hoặc build theo lệnh hiện có. Khi kiểm API, xác minh cả trạng thái và nội dung nghiệp vụ. Ghi rõ phần đã đọc mã, chạy local/mock, tích hợp môi trường thử và nghiệm thu thật. Chỉ báo test pass khi đã chạy. Tính đầu ra từ dữ liệu, dùng expected trong test, giữ dependency lớn ngoài milestone chưa cần.
5. Duyệt danh sách tệp, diff và trạng thái Git trước khi bàn giao. Bảo toàn thay đổi đang làm dở và phần đã stage của người khác. Giữ dữ liệu nhạy cảm ngoài Git. Chỉ commit, push, release, deploy, gọi dịch vụ thật hoặc đổi tài nguyên khi đã được giao thao tác đó cho đúng môi trường. Khi commit/push, kiểm phần stage, nhánh và remote. Cập nhật [PROGRESS.md](docs/PROGRESS.md) sau mỗi milestone. Giải thích cách thuật toán đi từ đầu vào và ràng buộc đến kết quả để developer có thể tự phát triển, kiểm chứng và trình bày trước giám khảo.

## Ca tham chiếu từ proposal

- **A/B/C.** Với 12 nhân viên, phương án cơ sở là B+C, lãi 205 triệu đồng. Khi chi phí B tăng 70 triệu đồng, chọn A+C, lãi 160 triệu đồng. A+B cần 14 người và phải báo không khả thi khi bị ép chọn.
- **X/Y/Z.** Gói D yêu cầu 15 người và một hợp đồng tương tự. X có 8 người và hợp đồng tương tự, Y có 7 người, Z có 9 người. X+Y và X+Z đạt theo giả định. Y+Z thiếu hợp đồng tương tự. Nếu Y rút trước cam kết, kiểm tra lại X+Z và tính lại Fair Share.
- **Bằng chứng và quyền.** Kiểm tra trích sai trang hoặc thiếu bằng chứng, lỗi OCR/API, truy cập chéo tenant, thao tác thiếu quyền, chỉ dẫn nhúng trong PDF và hoàn tác còn nhật ký. Khi đánh giá trích xuất, chia tập theo hồ sơ và ghi rõ nguồn dữ liệu. Các ca A/B/C và X/Y/Z là dữ liệu giả định. Các ngưỡng chất lượng và hiệu năng trong proposal cần kết quả đo trước khi báo đạt.
