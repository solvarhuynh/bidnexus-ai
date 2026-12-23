# Tiến độ

## Nền tảng và prototype synthetic · 22/12/2026

Giữ ba thư mục theo vai trò và dùng FastAPI modular monolith, React/Vite/Nginx và PostgreSQL. Người khởi tạo phụ trách AI/ML và tích hợp cả ba vai trò trong giai đoạn nền tảng. Kinh tế/BA phối hợp ngoài repo. Xem quy trình tại [AGENTS.md](../AGENTS.md) và các luồng tại [ARCHITECTURE.md](ARCHITECTURE.md).

| Phần | Trạng thái | Phạm vi bàn giao |
| --- | --- | --- |
| Nền tảng | **IMPLEMENTED · TESTED** | FastAPI, readiness, Pydantic, React, Compose, lockfiles và cấu hình CI. Workflow GitHub Actions chờ lần chạy trên GitHub. |
| Dữ liệu | **IMPLEMENTED · TESTED** | Fixture A/B/C và X/Y/Z. Bộ sinh theo seed tạo 20 doanh nghiệp, 8 gói và 5 kịch bản stress. API quyết định dùng fixture cố định. |
| Document Intelligence | **PARTIAL · TESTED** | Upload và mẫu PDF, hash, trang, đoạn, truy xuất từ khóa, bằng chứng và cờ OCR. Gợi ý có trạng thái chưa xác minh. Điều kiện demo được duyệt thủ công và có nguồn PDF mẫu. |
| Năng lực, liên danh và Fair Share | **IMPLEMENTED · TESTED** | Quy tắc PASS/FAIL/UNKNOWN, lịch, phạm vi điều kiện và consent. Duyệt tổ hợp chứa doanh nghiệp gốc, kiểm ứng viên rút và chia Shapley theo tập thành viên. |
| Danh mục và mô phỏng | **IMPLEMENTED · TESTED** | CP-SAT, kiểm nguồn lực theo khoảng thời gian, giá sàn, xung đột và chọn bắt buộc. Mô phỏng công suất, SLA và khoảng chi phí theo seed. Lợi nhuận có điều kiện theo giả định trúng và thực hiện. |
| Live Control và báo cáo | **PARTIAL · TESTED** | Giao diện so sánh cơ sở/kịch bản, lý do, tài nguyên, thời gian tính, lịch sử trong phiên và bản xem báo cáo. PostgreSQL phục vụ readiness. |
| API VNPT và đánh giá mô hình | **BLOCKED** | Có interface OCR. Tích hợp SmartReader/SmartBot cần tài liệu API và quyền truy cập. PhoBERT, Hybrid RAG, reranker và benchmark cần tập HSMT có quyền sử dụng, nhãn và split. |
| Vận hành môi trường chia sẻ | **NOT IMPLEMENTED** | Lưu nghiệp vụ, xác thực/tenant/RBAC, phân quyền tài liệu, phê duyệt, undo bền vững, nhật ký và xuất DOCX/XLSX. |

### Bằng chứng nghiệm thu

| Môi trường | Lệnh và quan sát |
| --- | --- |
| Backend local · Python 3.11 | Trong `backend/platform/backend`, `uv run --locked ruff check .` qua và `uv run --locked python -m pytest -q` qua 42 ca. Unit và HTTP qua ASGI, mock DB trong test readiness. QA chạy độc lập cũng qua 42 ca. |
| Frontend · Node 22.24.0 | Docker build chạy `npm ci` và `npm run build`. `npm run lint` và `npm run typecheck` qua trong image build. Rollup cảnh báo annotation từ Zod và vẫn tạo bundle. |
| Docker Compose local | `docker compose -p bidnexus-foundation-check up --build --wait` đưa cả ba service lên healthy. FastAPI trực tiếp và Nginx nhận readiness từ PostgreSQL thật. |
| Playwright qua Nginx | Thấy B+C lãi 205 triệu VND, A+C lãi 160 triệu sau tăng chi phí B, ép A+B vô nghiệm do cần 14 người trong khi có 12, và Y rút thì X+Z. Kiểm PDF mẫu, multipart upload, văn bản trang nguồn, báo cáo và chiều ngang tại 390 px. |
| Playwright qua Vite | Frontend kiểm điểm vào phát triển với Uvicorn thật sau khi giữ Host gốc qua proxy Vite. Các ca kịch bản, reset, upload và trạng thái lỗi PDF đã qua. |
| Phản hồi local | 20 POST nối tiếp qua HTTP/Nginx trên bốn kịch bản demo. p95 40,48 ms, lớn nhất 44,52 ms, tính từ gửi request đến đọc JSON. Đây là số đo của một lần chạy local với fixture nhỏ. |
| QA bảo mật | Đã rà soát local luồng PDF, consent, biên API và hash/integrity dependency. Lần rà soát nền tảng chưa tra cơ sở dữ liệu advisory hoặc kiểm thử môi trường chia sẻ. Đã sửa `.gitignore` để checkout mới có script mà test và hướng dẫn sử dụng. |

### Mốc tiếp theo

Xác nhận quyền sử dụng HSMT và thông tin tích hợp VNPT. Hoàn thiện luồng xác minh điều khoản theo trang trước khi chuyển bằng chứng từ hồ sơ mới vào rule engine. Gắn phiên bản, quyền và audit khi lưu kịch bản. Xem [kế hoạch dữ liệu](DEVELOPMENT.md#dữ-liệu-và-quyền-sử-dụng), [lộ trình](PROGRESS.md#lộ-trình) và [cách chạy demo](PROGRESS.md#kịch-bản-chấp-nhận).


## Kịch bản chấp nhận


[Fixture JSON](../data/synthetic/demo-cases.json) lưu đầu vào và kết quả kỳ vọng riêng cho từng ca. API chạy thuật toán từ đầu vào. Các test đối chiếu với kết quả kỳ vọng.

| Case | Thao tác | Kết quả chấp nhận |
| --- | --- | --- |
| 01 — Danh mục | Tối ưu A/B/C với 12 người rồi tăng chi phí B thêm 70 triệu VND. | Ban đầu B+C, lãi 205 triệu, dùng 10 người. Stress chọn A+C, lãi 160 triệu, dùng 12 người. A+B cần 14 người. |
| 02 — Liên danh | Gói D cần 15 người và một hợp đồng tương tự. Đánh giá XY/XZ/YZ, sau đó cho Y rút. | XY và XZ PASS. YZ FAIL vì thiếu hợp đồng tương tự. Đánh giá lại XZ theo toàn bộ ràng buộc. Trả infeasible nếu mọi thay thế bị loại. |
| 03 — Shapley | Tính cho ba ứng viên, rồi tính lại trên liên danh XY. | X/Y/Z lần lượt 60/15/15 triệu VND. Với XY, X/Y là 45/45 triệu VND, không có phân bổ cho Z. |
| 04 — Không khả thi | Ép chọn A+B dưới giới hạn 12 người. | INFEASIBLE và lý do staff cần 14, có 12. Giữ nguyên ràng buộc. |

1. Chạy ứng dụng theo [README](../README.md). Vào **Hồ sơ thầu**, mở PDF mẫu gói D và tra cứu `nhân sự`. Chỉ cho người xem số trang, đoạn dẫn và trạng thái gợi ý chưa xác minh. Hai điều kiện đã duyệt thủ công cho demo xuất hiện trong luồng liên danh.
2. Vào **Điều hành kịch bản**, xem danh mục cơ sở và đổi chi phí gói B thêm `70` triệu đồng. Bấm **Tính lại kịch bản** và so sánh hai cột. Giải thích rằng lợi nhuận là doanh thu trừ chi phí theo giả định trúng và thực hiện các gói đã chọn.
3. Bấm **Đặt lại**, ép chọn A và B rồi tính lại. Chỉ ra giới hạn 12 người và trạng thái `INFEASIBLE`.
4. Đặt lại, cho Y rút và tính lại. Mở **Liên danh** để xem X+Z, đối chiếu nguyên nhân Y+Z không đạt ở ca cơ sở và xem Fair Share theo thành viên được chọn.
5. Mở **Hồ sơ và báo cáo** để xem kịch bản và bản xem trước trong phiên hiện tại. Các mốc lưu bền, duyệt và xuất file được theo dõi tại [lộ trình](PROGRESS.md#lộ-trình).


## Phạm vi sản phẩm


BidNexus AI thuộc VNPT AI Hackathon 2026, Track 1 – The Dreamer, Đề 06 Bidding. Khách hàng đầu tiên dự kiến là nhà thầu SME trong ngành vệ sinh công nghiệp và vận hành cơ sở. Chuyên viên đấu thầu cần đọc bằng chứng và đối chiếu điều kiện. Vận hành và tài chính cung cấp lịch, công suất và chi phí. Người có thẩm quyền duyệt phương án.

Câu hỏi trung tâm là nên dự gói nào, cùng ai, và nếu trúng có đủ khả năng thực hiện có lãi hay không.

## Luồng MVP dự kiến

1. Nhập PDF/scan HSMT. Tách điều khoản và hiển thị đoạn, trang nguồn để xác minh.
2. Đối chiếu năng lực và lịch. Kết quả là PASS, FAIL hoặc UNKNOWN.
3. Khi thiếu điều kiện, tìm đối tác đã đồng ý, kiểm tra tổ hợp và giải thích Fair Share để hỗ trợ đàm phán.
4. Mô phỏng biến động chi phí, nhân lực, khối lượng và đối tác. Kiểm tra lại tư cách và ràng buộc HSMT.
5. Chọn danh mục nhiều gói trong năng lực còn lại, với giá sàn nội bộ và biên lợi nhuận tối thiểu.
6. Live Control Center cho phép thay giả định, khóa hoặc ép chọn, so sánh trước/sau, duyệt và hoàn tác có lịch sử.
7. Xuất checklist có dẫn nguồn, dự toán, phân công và bản nháp DOCX/XLSX sau duyệt.

MVP giới hạn ở một ngành. Dự báo xác suất thắng, camera/robot và ERP thuộc phạm vi mở rộng khi có dữ liệu và nhu cầu xác nhận. Câu hỏi pháp lý, tư cách và thỏa thuận cuối cùng do người có thẩm quyền xét. Trạng thái triển khai hiện tại ở [PROGRESS.md](PROGRESS.md), ca chấp nhận ở [kịch bản chấp nhận](PROGRESS.md#kịch-bản-chấp-nhận).


## Lộ trình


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


## Rà soát giao diện và triển khai · 22/12/2026

- Gom tài liệu về ba file chính, giữ API/data contracts, ADR, dữ liệu, bảo mật và lộ trình. Đổi tên module thành Intelligence, Decision Engine và Platform.
- README dùng banner sẵn có và SVG pipeline nguyên bản theo phong cách vẽ tay. Sơ đồ phân biệt đường xử lý PDF hiện tại, fixture quyết định và bước xác minh/tích hợp dự kiến.
- Kiểm advisory dependency: `npm audit` trên toàn bộ dependency frontend (gồm dev) và `pip-audit` trên dependency production xuất từ uv lock đều không phát hiện lỗ hổng đã biết trong lần chạy này. Kết quả phụ thuộc cơ sở dữ liệu advisory tại thời điểm kiểm, không thay thế kiểm thử bảo mật ứng dụng.
- Kiểm liên kết local: mục tiêu tài liệu/code đều tồn tại; ảnh giao diện được bổ sung khi bản giao diện mới hoàn thiện. SVG hợp lệ theo bộ đọc XML.

### Bằng chứng bản làm mới

Web đã triển khai: **https://trungnghia1862--bidnexus-ai-web.us-east.modal.run**. Modal workspace `trungnghia1862`, app `bidnexus-ai`, CPU 1 core/RAM 1 GiB, tối đa hai container. Không có GPU, huấn luyện hay Volume. Frontend trên cloud khớp bản nguồn `b8b9239`; các thay đổi tài liệu sau đó không đổi runtime.

| Kiểm tra thực tế | Kết quả |
| --- | --- |
| Backend Python 3.11 | `uv run --locked ruff check .` qua; `uv run --locked python -m pytest -q`: **53 passed**, 12,61 giây. Bao gồm 9 ca origin public/local và 2 ca static hosting mới. |
| Frontend | Lint, typecheck, build qua local. Docker và Modal đều build bằng Node 22; Rollup còn cảnh báo annotation từ Zod nhưng build hoàn tất. |
| Compose sau đổi module | Rebuild bằng đường dẫn `backend/platform`; PostgreSQL, FastAPI và Nginx đều healthy. `/ready` trả database `ok`; smoke qua Nginx cổng 8080 qua. |
| Modal HTTP smoke | `python deploy/smoke.py <origin>` qua: HTML/CSP, health, B+C 205 triệu, stress A+C 160 triệu, ép A+B vô nghiệm, Y rút còn XZ, PDF mẫu hai trang và origin ngoài trả 403. |
| Playwright trên Modal | Thao tác form thật: tăng chi phí B, reset, ép chọn vô nghiệm, Y rút, PDF mẫu và multipart upload synthetic trả 200. Tám màn hình ở 390 px không tràn ngang; không có JavaScript `pageerror`. |
| Tài liệu và ảnh | Hai ảnh README chụp từ bản Modal: tổng quan cơ sở và so sánh kịch bản B tăng 70 triệu. SVG hợp lệ, tài liệu local và asset được kiểm liên kết. |
| Review độc lập | Trace deployment phát hiện parser `python -I` không đọc `PYTHONPATH`; đã sửa bằng cài package backend vào image. Live PDF sample/upload xác nhận bản sửa hoạt động. |

`/ready` của Modal trả 503 với PostgreSQL chưa cấu hình; `/health` và demo synthetic hoạt động. Trình duyệt có thể ghi network error cho probe readiness này. Bản demo chưa có xác thực, tenant hoặc lưu nghiệp vụ bền vững; không dùng cho hồ sơ nhạy cảm. Các kết quả 42 test và benchmark local phía trên thuộc nền tảng trước đợt làm mới, không phải phép đo hiệu năng cloud.

Mốc tiếp theo giữ nguyên: chờ người dùng cung cấp dataset có quyền sử dụng, nhãn/split và thông tin API trước khi phát triển OCR/model/RAG hoặc fine-tuning. Không khởi chạy training trong đợt triển khai web.

## Giao diện và Expo Go

Web dùng Be Vietnam Pro cho nội dung và Manrope cho tiêu đề/số liệu. Bản chỉnh tiếp bổ sung bóng nhiều lớp, tab/menu trượt, biểu đồ chuyển dữ liệu, số liệu chuyển giá trị, ánh sáng theo chuột trên khối lợi nhuận và skeleton chờ tải. Sửa specificity CSS để nút phụ giữ đúng màu. Runtime web trên Modal tương ứng commit `478a796`. README bỏ tiêu đề và câu lặp dưới banner. Các quyết định và nguồn tham khảo nằm trong [hướng dẫn thiết kế](DEVELOPMENT.md#thiết-kế-và-nguồn-tham-khảo).

Trên Modal, đã thử 8 màn hình ở 390, 820 và 1280 px, không tràn ngang hay có JavaScript `pageerror` trong lần kiểm. Form thật cho kết quả B+C 205 triệu, tăng chi phí B thì A+C 160 triệu, ép A+B không khả thi và Y rút còn XZ. HTTP smoke qua, gồm PDF mẫu hai trang. Kiểm bàn phím chuyển tab nguồn lực và tăng slider nhân sự, cùng chế độ giảm chuyển động hiển thị ngay số liệu đích. Ảnh tổng quan và kịch bản trong README được chụp lại từ Modal. Frontend lint/typecheck/build qua local và build Node 22 trong image Modal. Backend local có 56 test từ lần bổ sung cấu hình Gemini tùy chọn; đợt chỉnh UI này không đổi backend.

App Expo SDK 58 có bốn tab dùng API demo, font tương ứng với web, bóng nhẹ, nền tab trượt, phản hồi nhấn và haptics. Đã kiểm tra TypeScript, Expo Doctor 20/20 và bundle Android/iOS. Bản xem trước React Native Web gọi API Modal qua cùng origin, tăng chi phí B được 160 triệu, đặt lại 205 triệu, Y rút còn XZ và đọc PDF mẫu hai trang, không có JavaScript `pageerror` trong lần thử. Kiểm chứng render, tốc độ animation và haptics trên điện thoại thật còn chờ.

`npm audit` của app còn 16 cảnh báo dependency bắc cầu (5 moderate, 11 high), gồm chuỗi Expo tooling → plist/minimatch và react-native-svg → css-what. `npm audit fix` tương thích chưa giải quyết hết. Đề xuất `--force` đổi major Expo/SVG nên chưa áp dụng trong đợt chỉnh UI. Cần theo dõi bản vá tương thích trước khi phát hành app production. Kết quả audit frontend bằng 0 không bao gồm app mobile.

## Liquid Glass và chuyển động web · 22/12/2026

Runtime mới trên [Modal](https://trungnghia1862--bidnexus-ai-web.us-east.modal.run) khớp nguồn `4fb0147`: entry `index-DdwfVjhY.js`, CSS `index-CPM1EWTb.css`. Sidebar và điều khiển nổi dùng kính CSS, viền sáng và bóng nhiều lớp; khối lợi nhuận dùng giọt nước SVG nguyên bản có chuyển động theo chuột. Giữ nền đặc cho nội dung dữ liệu. Bổ sung trả focus khi đóng menu bằng Escape và sửa cấu trúc nhãn slider. Ảnh trang trí web cũ đã được bỏ; app Expo giữ tài nguyên và giao diện riêng.

[DESIGN.md](../frontend/web/DESIGN.md) ghi nguồn tham khảo, các skill đã áp dụng, cấu hình font/vật liệu/motion, lỗi đã gặp và quy trình dùng lại. Đã cài `improve-animations`, `apple-design`, `improve-react` và Frontend Design của Anthropic với alias riêng; dùng UI Skills `baseline-ui` và `fixing-motion-performance`. Đợt này không dùng Figma MCP hay sinh ảnh AI.

| Kiểm tra | Bằng chứng bản Liquid Glass |
| --- | --- |
| Frontend local và cloud | Lint, typecheck, build qua local; Modal build bằng Node 22 qua. Entry JS 437,59 kB (gzip 135,75 kB), chunk Motion tải riêng 116,47 kB (gzip 41,04 kB), CSS 32,08 kB (gzip 8,69 kB). Tách entry không đồng nghĩa giảm tương ứng tổng JavaScript. Còn hai cảnh báo annotation từ dependency Zod. |
| Font và CSP | Phát hiện Vite nhúng một subset Manrope nhỏ thành `data:` URL, bị `font-src 'self'` chặn. Đã cấu hình xuất mọi font thành file riêng, giữ CSP. Build có 18 tham chiếu font hợp lệ và không còn font inline. Sau deploy `4fb0147`, reload cloud xác nhận đúng asset, font Be Vietnam Pro/Manrope Variable ở trạng thái loaded, không có lỗi console, request thất bại hoặc `pageerror` trong lần kiểm. |
| React Doctor 0.9.23 | Quét toàn bộ 16 tệp nguồn/cấu hình, gồm file kính mới: 0 lỗi, 20 cảnh báo, 74/100; trước sửa là 26 cảnh báo, 69/100. Còn cảnh báo độ phức tạp App/Documents và utility export, cùng các gợi ý hash anchor, lookup fixture nhỏ, table header trùng, mutation tính thử không lưu dữ liệu và kiểm HTTP status bằng mảng. Chưa xem điểm này là đạt chất lượng production. |
| Modal HTTP smoke | Qua HTML/CSP, health, B+C 205 triệu, A+C 160 triệu khi B tăng 70 triệu, ép A+B không khả thi, Y rút còn XZ, PDF mẫu hai trang và origin ngoài bị từ chối. |
| Playwright trên cloud | Thử form thật cho cả bốn ca và đặt lại; kiểm giải thích cần 14/có 12, liên danh X+Z, slider nhân sự bằng bàn phím và PDF mẫu chuyển sang trang 2 trên bản `26aab2d`. Sau sửa đóng gói font ở `4fb0147`, kiểm lại kịch bản B tăng 70 triệu: A+C, 160 triệu, chênh lệch -45 triệu; đặt lại về cơ sở. Kiểm lại tám màn hình × 390/820/1440 px: không tràn ngang, không có JavaScript `pageerror`. |
| Tương tác và tùy chọn | Menu mobile đóng bằng Escape trả focus về nút mở; chọn trang đóng menu. Đổi tab liên tục giữ đúng trạng thái cuối. Giọt nước nhận pointer và về tâm khi rời. Giảm chuyển động + tăng tương phản sau reload: số đích 205, giọt nước đứng yên, sidebar nền trắng và không backdrop blur. |
| Ảnh và tài liệu | Ảnh tổng quan và stress scenario trong README chụp lại từ cloud `4fb0147`, chờ font tải và số đạt đích trước khi chụp. Các liên kết local trong tài liệu thiết kế/Platform/Development đều tồn tại; `docs/` giữ ba file Markdown chính. |
| GitHub Actions | [Run 51073179999](https://github.com/solvarhuynh/bidnexus-ai/actions/runs/51073179999) cho nguồn `4fb0147`: backend lint/test, frontend lint/typecheck/build và mobile typecheck/bundle Android/iOS đều thành công. |

Kính web là mô phỏng CSS/SVG, chưa có khúc xạ nền native của Apple. Chưa đo frame rate trên thiết bị yếu hoặc kiểm trực tiếp tùy chọn giảm trong suốt của hệ điều hành; đã kiểm fallback tăng tương phản dùng chung CSS. Phiên bản Motion hiện tại đọc tùy chọn giảm chuyển động lúc khởi tạo, cần reload sau khi đổi tùy chọn. `/ready` trên Modal vẫn trả 503 do chưa cấu hình PostgreSQL; đây là trạng thái đã biết của public synthetic demo. Backend, model và milestone dữ liệu không đổi trong đợt này.

## Skill cho ML và hệ thống · 22/12/2026

Đã khảo sát 12 mục ở nhóm Machine Learning của [mdskills](https://www.mdskills.ai/tags/machine-learning), đối chiếu repo gốc và cài chín skill chọn lọc vào Codex local. Năm skill chính chủ Hugging Face: `trl-training`, `train-sentence-transformers`, `huggingface-datasets`, `huggingface-trackio`, `hf-cli` tại revision `a36995947892afcd42e27f168c9d9962f54ff273`. Bốn skill cộng đồng từ wshobson/agents: `architecture-patterns`, `api-design-principles`, `llm-evaluation`, `python-testing-patterns` tại revision `9b7e23a38c2224c4e5d04bcda73b690a529f9e97`.

Kiểm đầy đủ 52 tệp đã cài, gồm reference và script: Git blob hash khớp tree của hai revision, có frontmatter name/description tương ứng chín skill. Đã đọc hướng dẫn chính và rà các mẫu liên quan đến training, tracking và upload. Không chạy các script training đi kèm. Bỏ qua `ml-pipeline-workflow` thiếu reference/asset tại revision được kiểm.

[DEVELOPMENT](DEVELOPMENT.md#skill-cho-ml-và-hệ-thống) ghi nguồn, lệnh cài tái lập, cách cập nhật revision và ba luồng riêng cho PhoBERT, embedding/reranker, LLM. AGENTS dẫn tới phần này và ghi điều chỉnh public Hub push, cloud tracking, session upload theo phạm vi repo. `docs/` giữ ba file Markdown chính.

Kiểm 33 liên kết local trong ba tài liệu thay đổi đều tồn tại, gồm heading đích; `git diff --check` qua. Không chạy lại test/build ứng dụng cho thay đổi hướng dẫn và tài liệu này.

Đợt này chỉ cài hướng dẫn và cập nhật tài liệu: chưa cài dependency ML vào ứng dụng, chưa train, chưa cấp GPU, chưa upload dataset/model/metrics và chưa tạo điểm benchmark. Chờ dataset có quyền sử dụng, nhãn và split trước milestone mô hình. Runtime web/app và bản deploy giữ nguyên.

## Font viết tay cho pipeline · 22/12/2026

[pipeline.svg](assets/pipeline.svg) dùng Excalifont Regular từ Excalidraw revision `ef83808fcbf0824361c656df229b41ba2d5bb9a4`. Đã đối chiếu Git blob của font, chuyển chữ thành vector với glyph dùng lại qua tham chiếu nội bộ; SVG tự chứa, không phụ thuộc Segoe Print/Comic Sans hay font tải ngoài. Metadata giữ nguồn, tác giả và SIL Open Font License 1.1; title/description và nhãn `aria-label` giữ nội dung truy cập được. Tăng nhẹ cỡ chữ, tách dòng portfolio/partners và thêm nền cho chú thích đường nối để dễ đọc.

Đã kiểm XML và tham chiếu nội bộ; Playwright render đủ 37 nhãn, không có nhãn vượt canvas 1440 × 760. Đã xem ảnh thực tế ở chế độ SVG nhúng qua `<img>` giống README, chữ viết tay hiển thị đầy đủ. Thay đổi chỉ thuộc asset/tài liệu nên không chạy lại test/build ứng dụng.

## Xanh lá, banner và kính mờ · 22/12/2026

Runtime trên [Modal](https://trungnghia1862--bidnexus-ai-web.us-east.modal.run) tương ứng nguồn `f558563`, deployment `v9`: entry `index-DOhFoM-h.js`, CSS `index-DC__wuaT.css`. Đổi xanh chủ đạo sang `#087443`, làm sáng màu biểu đồ và khối lợi nhuận. Sidebar dùng lớp trắng trong hơn, blur 28 px, viền sáng và bóng nhẹ; mục đang chọn dùng kính xanh mint. Ba quầng xanh tròn nằm sau nền để lớp kính thấy được màu bên dưới; dùng gradient tĩnh, không thêm vòng lặp animation blur.

Banner chuyển sang xanh lá–trắng tại `docs/assets/banner.gif`, cập nhật đường dẫn README và giữ nguyên chữ, 46 frame, alpha, timing, disposal, loop cùng dung lượng 1.399.502 byte. Hai ảnh README được chụp lại từ cloud trong phiên Chrome headless riêng, viewport 1440 × 1000, DPR 1, chờ font và số liệu hoàn tất chuyển động. [DESIGN.md](../frontend/web/DESIGN.md) ghi lại bảng màu, vật liệu kính và fallback.

| Kiểm tra | Bằng chứng |
| --- | --- |
| Frontend | Lint và build gồm TypeScript qua local; image Modal build thành công từ nguồn cuối. Còn hai cảnh báo annotation Zod đã biết. |
| Cloud rollout | Ban đầu quan sát thấy HTML và asset thuộc hai phiên bản, có entry trả 404. Các lượt kiểm tiếp theo nhận thống nhất bản `v9`: 12 probe HTML, 8 probe entry và ba lần tải trang; phiên Chrome riêng xác nhận đúng entry, màu và blur, không có response lỗi ngoài probe readiness đã biết. |
| Smoke | Bổ sung tải các JS/CSS được HTML tham chiếu và kiểm Content-Type, tránh báo qua khi chỉ HTML/API hoạt động. Smoke thật qua cả assets, CSP, health, bốn ca quyết định, PDF hai trang và từ chối origin ngoài. Mock thiếu hashed entry trả 404 xác nhận smoke thất bại; Ruff của script qua. |
| Trình duyệt riêng | Đúng tám màn hình × 390/820/1440 px, không tràn ngang, không có JavaScript `pageerror`. Form thật: B tăng 70 triệu → A+C, 160 triệu; ép A+B → không khả thi; đặt lại → 205 triệu. Menu mobile đóng bằng Escape trả focus. |
| Tùy chọn truy cập | Giảm chuyển động và tăng tương phản sau reload: sidebar trắng, blur tắt, quầng nền tắt. CSS có fallback nền sáng cho trình duyệt không hỗ trợ backdrop. |

`/ready` trên Modal vẫn chưa có PostgreSQL như phạm vi demo trước đó. Không đổi backend nghiệp vụ, app Expo hay milestone dữ liệu trong đợt chỉnh màu này; không khởi chạy GPU/training/Volume. `docs/` tiếp tục giữ ba tài liệu Markdown chính.

## Tách thư mục ứng dụng và chỉnh bố cục · 22/12/2026

`backend/`, `frontend/` và `mobile/` là ba ứng dụng ở gốc repo do Full-stack phụ trách. Người khởi tạo phụ trách `ai/` và tích hợp nền tảng giai đoạn đầu. Optimization phụ trách `decision-engine/` và mã thuật toán trong FastAPI. Kinh tế/BA phối hợp ngoài repo. CI, Compose, Docker, Makefile, Modal, bộ nạp fixture và tài liệu đã chuyển sang đường dẫn mới. `GUIDE.md` là tài liệu học và luyện phỏng vấn cá nhân, được Git bỏ qua.

Web dùng xanh rừng trầm, quầng nền sage và sidebar kính mờ. Các tổ hợp liên danh có thẻ riêng. Các màn hình so sánh dùng hai thẻ bo góc, có khoảng cách và xếp dọc khi vùng nội dung hẹp. Hai ô chọn PDF và nhập từ khóa có cùng chiều cao 46 px và bán kính 9 px. Banner dùng xám bạc với một chút xanh sage, giữ 46 frame và timing. Zod được cấu hình `jitless` trước khi khởi tạo schema để bỏ probe `eval` dưới CSP.

| Kiểm tra | Bằng chứng |
| --- | --- |
| Backend và Compose | Ruff và 56 test Python qua. PostgreSQL, FastAPI và Nginx healthy; `/ready` trả `database: ok`. Smoke qua Nginx kiểm frontend assets, CSP, nghiệp vụ và PDF. |
| Web | ESLint, TypeScript và Vite build qua. Playwright kiểm luồng PDF mẫu, upload PDF, mở bằng chứng, các thẻ liên danh, mô phỏng, danh mục, kịch bản và báo cáo ở 390, 820 và 1440 px trên Docker và Modal. Kiểm hai ô PDF cùng kích thước, khoảng cách giữa thẻ, kết quả 205/160 triệu, A+B cần 14/có 12 người và Y rút còn X+Z. Không có lỗi JavaScript hay vi phạm CSP trong lượt chạy cuối. |
| Mobile | TypeScript, bundle Android và iOS qua. Metro chạy từ `mobile/`. Render, thao tác và haptics trên điện thoại thật còn chờ kiểm. Audit còn 16 advisory dependency (5 moderate, 11 high). |
| Deploy và tài liệu | [Modal](https://trungnghia1862--bidnexus-ai-web.us-east.modal.run) `v10`, mã runtime `920434c`, entry `index-BWkQuKmA.js` và CSS `index-wDGbaY6o.css`. Smoke public qua, hai ảnh README chụp lại từ bản này. `docs/` có ba Markdown chính. |

Public demo trên Modal dùng dữ liệu giả lập. `/ready` trả 503 với `database: not_configured`; bản Compose local đã kiểm kết nối PostgreSQL. Mốc tiếp theo chờ dataset có quyền sử dụng, nhãn và split.

## Workspace theo thành viên · 23/12/2026

Backend chuyển mã nguồn và test vào ba workspace sở hữu riêng. `backend/ai/src/` chứa bộ đọc và truy xuất PDF, `backend/decision-engine/src/` chứa thuật toán tối ưu và mô phỏng, còn `backend/full-stack/src/` chứa FastAPI, cấu hình và tích hợp dữ liệu. FastAPI phụ thuộc vào hai package nghiệp vụ và các schema dùng chung tại `backend/common/`. Một lockfile uv quản lý cả backend. React và Expo nằm tại `frontend/web/` và `frontend/app/`.

| Kiểm tra | Bằng chứng |
| --- | --- |
| Backend và Compose | Ruff và 56 test qua. PostgreSQL, FastAPI và Nginx khởi động healthy từ cấu trúc mới. Smoke xác nhận tài nguyên web, kết quả tối ưu và PDF mẫu hai trang. |
| Luồng web qua Compose | Chromium kiểm mẫu và upload PDF qua tiến trình Python riêng, liên danh và mô phỏng tại 390, 820 và 1440 px. Các ca 205/160 triệu, ép A+B và Y rút đều qua. |
| Frontend và Expo | ESLint và Vite build kèm TypeScript qua. Expo typecheck và xuất bundle Android/iOS qua. Chưa kiểm trên điện thoại thật. |
| Modal | Bản `v11` build và cài bốn package backend. Smoke public xác nhận tài nguyên web, kết quả tối ưu và PDF. Demo public tiếp tục dùng dữ liệu giả lập, còn readiness với PostgreSQL đã kiểm trên Compose. |
