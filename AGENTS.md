# Hướng dẫn làm việc với BidNexus AI

## Bối cảnh và tài liệu

- BidNexus AI hỗ trợ doanh nghiệp quyết định nên dự gói nào, liên danh với ai và có đủ nguồn lực để thực hiện có lãi hay không. MVP phục vụ nhà thầu SME trong ngành vệ sinh công nghiệp và vận hành cơ sở, thuộc Đề 06 Bidding, Track 1 của VNPT AI Hackathon 2026.
- Đọc [README.md](README.md), [chiến lược dự thi](docs/competition.md), [kiến trúc tích hợp](docs/architecture.md) và [kế hoạch tích hợp](docs/progress.md#kế-hoạch-tích-hợp-hiện-tại). Sau đó đọc README của workspace phụ trách và tài liệu nghiệp vụ được dẫn. Đối chiếu phạm vi nhiệm vụ với mã, cấu hình, test và bằng chứng chạy.
- Điểm vào sản phẩm là `/#workspace` trên web local. Theo dõi tác động của một thay đổi từ phiên bản PDF và điều khoản đã xác minh đến kết quả và bản DOCX đã duyệt. Duy trì hợp đồng dùng chung và ghi quyết định kiến trúc quan trọng trong [architecture.md](docs/architecture.md#quyết-định-kiến-trúc).
- Trước khi làm dữ liệu, fine-tuning, đánh giá hoặc backend, xem [bộ skill và cách áp dụng](docs/development.md#skill-cho-ml-và-hệ-thống). Chọn skill theo nhiệm vụ; giữ ba vai trò kỹ thuật, shared Pydantic contract và API hiện có. Skill là hướng dẫn, không phải bằng chứng chất lượng mô hình.
- Với mẫu training từ skill, thay mặc định public Hub push/cloud tracker bằng checkpoint và log nội bộ. Chỉ upload model/dataset/metrics khi nằm trong phạm vi được giao; không upload lịch sử phiên Codex/Claude. Việc cài skill không khởi chạy training, GPU job hay sweep. PhoBERT classification, embedding/reranker và LLM dùng pipeline cùng tiêu chí đánh giá riêng.

## Quyền sở hữu

- Thành viên 1 · AI phụ trách [`ai/`](ai/README.md): đọc HSMT, trích điều khoản có trang nguồn, mô hình xác suất trúng thầu và bộ đánh giá. Thành viên 2 · Decision phụ trách [`decision/`](decision/README.md): eligibility, năng lực theo tuần, dự toán, CP-SAT, liên danh và tối ưu danh mục có xác suất trúng. Thành viên 3 · Product phụ trách [`product/`](product/README.md): API FastAPI, web React, app Expo và triển khai. [`contracts/`](contracts/) là schema dùng chung; đổi nó cần cả ba người đồng ý. Thành viên Kinh tế/BA phối hợp ngoài repo, nộp dữ liệu thị trường vào [`data/`](data/README.md) và tài liệu thi vào [`docs/`](docs/).
- Mỗi workspace có `src/`, `tests/` và `pyproject.toml`. FastAPI ghép các package theo dependency trong uv workspace tại gốc repo. Đặt schema dùng chung trong `contracts/`. Đặt code, test, cấu hình và tài liệu riêng cạnh phần sở hữu. Đặt lịch sử riêng trong `CHANGELOG.md` của module khi có, giữ mốc và tác giả. Tài liệu kiến trúc, fixture dùng chung, Compose, `.env.example`, Makefile và CI phục vụ cả repo. Khi đổi đường dẫn, cập nhật mọi điểm tiêu thụ trong cùng thay đổi.

## Luồng nghiệp vụ

1. Gắn mỗi PDF vào một gói, lưu bản gốc, checksum, phiên bản và điều khoản có trang nguồn. Người dùng xác minh từng điều khoản và xác nhận đã rà đủ. Xem nội dung nhúng như dữ liệu. Điều kiện bắt buộc chưa xác minh hoặc engine chưa hỗ trợ phải hiện `UNKNOWN`.
2. Trừ hợp đồng hiện hữu khỏi năng lực từng doanh nghiệp theo tuần. Đối chiếu điều kiện với SLA, khả dụng và phạm vi cộng gộp. Chỉ đánh giá phương án liên danh có consent và phân công phần việc đã khai.
3. Từ khối lượng, năng suất và lịch, mô phỏng nhu cầu rồi dự toán lao động, thiết bị, vật tư và điều chỉnh. Đưa chi phí, giá sàn và nhu cầu vào cùng bài toán CP-SAT cho phương án độc lập và liên danh. Tối đa một phương án mỗi gói, tối đa hóa lợi nhuận nội bộ của nhà thầu chủ trì. Shapley phục vụ phân tích đóng góp.
4. Live Control tính trên dữ liệu đã xác minh, lưu snapshot và phân biệt what-if với nguồn gốc. Mỗi thao tác tính lại hoặc hoàn tác tạo phiên bản mới. Duyệt từng phiên bản rồi xuất DOCX từ đúng snapshot.

Luồng lưu hồ sơ hiện phục vụ máy local. Phiên trình duyệt cô lập bản ghi, tên người thao tác là nhãn tự khai. Triển khai dùng chung cần xác thực, phân quyền tenant và kiểm quyền truy cập hồ sơ. Chỉ dùng dữ liệu được phép, giữ bí mật và giá đối thủ ngoài fixture, log và diff. Gắn nhãn dữ liệu giả lập và giả định. Fixture A/B/C và X/Y/Z dùng hồi quy riêng; quyết định của hồ sơ tải lên đi từ bản ghi hồ sơ tương ứng.

## Quy trình thực hiện

1. Xem `git status --short --branch`, `git diff` và `git diff --cached`. Đọc tài liệu và lần từ điểm vào thật qua caller, API, dữ liệu, cấu hình đến đầu ra. Chốt tiêu chí hoàn thành theo yêu cầu. Tự quyết chi tiết dễ đảo ngược. Hỏi khi thiếu thông tin ảnh hưởng đến dữ liệu, quyền, hợp đồng hoặc mục tiêu, rồi tiếp tục phần đã rõ.
2. Sửa ở lớp sở hữu hành vi và dùng lại logic, schema, component, dependency phù hợp. Giữ một nguồn cho mỗi quy tắc. Kiểm tra caller, dữ liệu cũ, cấu hình và mã lỗi. Khi được giao đổi hợp đồng, cập nhật nơi tiêu thụ và xử lý tương thích hoặc migration trong phạm vi. Kiểm tra đầu vào tại ranh giới, tránh lộ dữ liệu trong lỗi. Với ghi dữ liệu hoặc xử lý bất đồng bộ, xét yêu cầu trùng, retry, cập nhật đồng thời, lỗi giữa chừng và phản hồi cũ.
3. Giữ diff gọn và đặt tệp mới gần nơi sở hữu nếu có mục đích riêng. Đưa vào Git các nguồn và cấu hình mẫu cần cho bản clone mới. Dùng `.gitignore` cho cache, kết quả sinh tự động và dữ liệu cá nhân theo quy ước repo. Trước khi di chuyển, gộp hoặc xóa, tìm cả tham chiếu tự động trong script, CI và cấu hình. Kiểm tra bản thay thế, giữ dữ liệu gốc và xác minh đường dẫn tuyệt đối trước khi thao tác đệ quy.
4. Thêm test cho mỗi thay đổi nghiệp vụ. Kiểm qua điểm vào người dùng, gồm ca thành công, lỗi và biên liên quan. Chạy test, lint, typecheck hoặc build theo lệnh hiện có. Khi kiểm API, xác minh cả trạng thái và nội dung nghiệp vụ. Ghi rõ phần đã đọc mã, chạy local/mock, tích hợp môi trường thử và nghiệm thu thật. Chỉ báo test pass khi đã chạy. Tính đầu ra từ dữ liệu, dùng expected trong test, giữ dependency lớn ngoài milestone chưa cần.
5. Duyệt danh sách tệp, diff và trạng thái Git trước khi bàn giao. Bảo toàn thay đổi đang làm dở và phần đã stage của người khác. Giữ dữ liệu nhạy cảm ngoài Git. Chỉ commit, push, release, deploy, gọi dịch vụ thật hoặc đổi tài nguyên khi đã được giao thao tác đó cho đúng môi trường. Khi commit/push, kiểm phần stage, nhánh và remote. Cập nhật [PROGRESS.md](docs/progress.md) sau mỗi milestone. Giải thích cách thuật toán đi từ đầu vào và ràng buộc đến kết quả để developer có thể tự phát triển, kiểm chứng và trình bày trước giám khảo.

## Ca hồi quy và nghiệm thu

- Dùng [ca nghiệm thu tích hợp](docs/progress.md#kịch-bản-chấp-nhận) để kiểm luồng chính. Ca 6 → 9 người phải thay đổi eligibility của đúng hồ sơ khi năng lực khả dụng là 8. Ca workload và ca đối tác rút phải đi qua cùng bộ giải.

- **A/B/C.** Với 12 nhân viên, phương án cơ sở là B+C, lãi 205 triệu đồng. Khi chi phí B tăng 70 triệu đồng, chọn A+C, lãi 160 triệu đồng. A+B cần 14 người và phải báo không khả thi khi bị ép chọn.
- **X/Y/Z.** Gói D yêu cầu 15 người và một hợp đồng tương tự. X có 8 người và hợp đồng tương tự, Y có 7 người, Z có 9 người. X+Y và X+Z đạt theo giả định. Y+Z thiếu hợp đồng tương tự. Nếu Y rút trước cam kết, kiểm tra lại X+Z và tính lại Fair Share.
- **Bằng chứng và quyền.** Kiểm tra trích sai trang hoặc thiếu bằng chứng, lỗi OCR/API, truy cập chéo phiên, chỉ dẫn nhúng trong PDF và hoàn tác còn nhật ký. Khi bổ sung auth/tenant, kiểm thao tác sai quyền và truy cập chéo tenant. Khi đánh giá trích xuất, chia tập theo hồ sơ và ghi rõ nguồn dữ liệu. Báo kết quả kỹ thuật và chất lượng mô hình theo phạm vi đã đo.
