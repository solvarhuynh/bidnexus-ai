# Tiến độ

## Trạng thái tích hợp hiện tại

| Phần | Trạng thái | Bằng chứng |
| --- | --- | --- |
| PDF, page evidence và version | **IMPLEMENTED · TESTED** | Workspace tender routes lưu checksum, PDF version, page text, requirement history và source retrieval. |
| Requirement verification và eligibility | **IMPLEMENTED · TESTED** | Requirement contract có verification actor/time. Mandatory `UNKNOWN` không được PASS. |
| Capacity theo tuần và cost model | **IMPLEMENTED · TESTED** | Operations tính capacity sau commitments, labor, equipment, materials, overhead, transport, contingency và floor price. |
| Simulation trước portfolio | **IMPLEMENTED · TESTED** | Nhu cầu theo tuần và nominal cost đi vào alternatives và CP-SAT. Cost risk trả contextual percentile có seed. |
| Independent/consortium unified portfolio | **IMPLEMENTED · TESTED** | Alternatives có ID toàn cục và cùng solver constraint mỗi tender tối đa một lựa chọn. Withdrawal làm vô hiệu hóa options liên quan rồi solve lại. |
| Live scenario persistence | **IMPLEMENTED · TESTED** | SQLite local hoặc PostgreSQL Compose, CAS revision, comparison, what-if snapshot và undo. |
| Approval và DOCX nội bộ | **IMPLEMENTED · TESTED** | Chỉ version `APPROVED` được export. Gói bàn giao đọc đúng snapshot và chứa các giả định kinh doanh đã nhập. |
| Web workflow | **IMPLEMENTED · TESTED** | Browser Compose đã upload multipart PDF, xác minh, tính V1/V2, hiển thị so sánh, duyệt V1, tải DOCX và kiểm 390 px không tràn ngang. |
| Mức chi tiết vận hành | **PARTIAL** | Lịch tính theo tổng người và thiết bị của công ty, năng suất khai theo gói. Phân vai, lịch từng người và biểu giá thay ca/làm thêm chưa có. |
| Đề xuất đối tác | **PARTIAL** | Workspace so sánh và chọn phương án trong tập liên danh đã khai. Tìm đối tác và tự lập phương án phân công còn mở. |
| Dữ liệu và nhà cung cấp AI | **PARTIAL** | Parser PDF văn bản đã chạy. Scan trả `NEEDS_OCR`. SmartReader, SmartBot và fine-tuning vẫn chờ dữ liệu và quyền phù hợp. |
| Triển khai dùng chung | **BLOCKED** | Workspace hiện chạy local. Cần xác thực, phân quyền tenant, định danh người duyệt và chính sách lưu giữ trước khi bật trên môi trường dùng chung. Modal và Expo hiện phục vụ demo synthetic. |
| XLSX và benchmark trên HSMT thật | **NOT IMPLEMENTED** | Định dạng bàn giao hiện tại là DOCX. Recall điều khoản, độ đúng trích xuất/trang nguồn, thời gian duyệt tay và ROI đều `NOT MEASURED`. |

Baseline audit `08dc78b` có 56 backend test theo báo cáo Gap Analysis. Ở baseline, hồ sơ PDF, danh mục A/B/C và ca liên danh D dùng các đường dữ liệu riêng. Bảng trên ghi trạng thái bản tích hợp local trên baseline đó.

### Bằng chứng tích hợp mới nhất

- Ruff và **69 test backend đạt** trong lần kiểm cuối (33,33 giây), gồm 6 ca API workspace. Web lint, typecheck, Vite build và Expo typecheck đều đạt. Vite còn hai cảnh báo annotation của Zod.
- Trong lần đo SQLite/TestClient, 2 PDF synthetic mất **1,706 và 1,620 giây/tệp**, thông lượng tuần tự **0,588 tệp/giây**. Tính lần đầu **22,559 ms**, tính lại **15,264 ms**, gồm thời gian tối ưu tương ứng **14,249 ms** và **1,616 ms**. Workload 480 → 640 làm giá sàn **67.075.000 → 87.475.000 VND**, với 0 vi phạm trong các ràng buộc được kiểm. Phạm vi phép đo là máy cục bộ và hai PDF mẫu.
- Browser Compose qua Nginx: multipart PDF 201, provenance và checksum đúng, 6 điều khoản xác minh, `READY_FOR_EVALUATION`, định mức UI 500.000 VND/giờ, V1 `APPROVED`, DOCX 200 với ZIP magic hợp lệ. Truy cập DOCX không có cookie trả `WORKSPACE_SESSION_REQUIRED`. Ở 390 px, `scrollWidth` là 375 và các bảng cuộn trong container.
- Lần kiểm Chromium qua Compose với PostgreSQL: workload 240 → 300 đưa giá sàn từ 315.000.000 lên 318.500.000 VND theo định mức của ca trình duyệt. Hoàn tác V1 tạo V3 `DRAFT`; DOCX tải sau hoàn tác vẫn chứa đúng phiên bản V1 đã duyệt và tên gói vừa nhập. Trang không tràn ngang ở 390 px, không phát sinh `pageerror`.
- `python deploy/smoke.py http://127.0.0.1:18080` đạt với asset build mới, baseline synthetic 205.000.000 VND và PDF 2 trang.
- [Sơ đồ pipeline](assets/pipeline.svg) đã kiểm đủ 37 nhãn vector trong Chromium và hiển thị được khi nhúng bằng thẻ ảnh trong README.

## Kịch bản chấp nhận

Các ca dùng PDF hoặc [fixture synthetic](../data/synthetic/demo-cases.json). Bằng chứng nằm trong [test tích hợp API](../backend/full-stack/tests/integration/test_workspace_api.py) và [test Decision Engine](../backend/decision-engine/tests/).

| Ca | Tầng kiểm | Kết quả |
| --- | --- | --- |
| 01 · Hồi quy | Engine, HTTP smoke | A/B/C chọn B+C, lãi 205 triệu VND. B tăng 70 triệu đổi sang A+C, lãi 160 triệu. Ép A+B vô nghiệm. XY và XZ đạt, YZ thiếu hợp đồng tương tự. Fair Share giữ 60/15/15 và 45/45 triệu VND. |
| 02 · PDF làm đổi eligibility | API | Cùng gói, PDF yêu cầu 6 người được chọn khi có 8. PDF phiên bản mới yêu cầu 9 người làm gói bị loại. PDF, checksum và trang nguồn vẫn truy lại theo phiên bản. |
| 03 · Điều khoản chưa xác minh | API, engine | Điều khoản bắt buộc chưa xác minh trả `UNKNOWN` và chặn chọn. |
| 04 · Thiếu nguồn lực theo tuần | Engine | Khả dụng 12 rồi 6, nhu cầu 8. Báo thiếu 2 người đúng tuần thứ hai và giữ giới hạn. |
| 05 · Workload làm đổi dự toán | Engine | Workload 240 → 300, nhu cầu người 6 → 8, thiết bị 2 → 3 và chi phí 315 → 396,5 triệu VND theo định mức mẫu. |
| 06 · Dự toán đi vào solver | API, engine | Dự toán mới nâng giá sàn gói A lên trên doanh thu và danh mục chuyển sang B. Test bộ giải đối chiếu với duyệt hết phương án trên tập nhỏ. |
| 07 · Liên danh cạnh tranh cùng danh mục | API, engine | Phương án XY/XZ cạnh tranh với gói độc lập dưới cùng giới hạn nguồn lực. Mỗi gói được chọn tối đa một phương án, lợi nhuận theo phần của nhà thầu chủ trì. |
| 08 · Đối tác rút | API | Rút Y thì chọn XZ sau khi giải lại danh mục. Rút cả Y và Z khi gói liên danh bị ép chọn trả `INFEASIBLE`. |
| 09 · Phiên bản và duyệt | API, browser | Duyệt V1, thay workload tạo V2, hoàn tác tạo V3 nháp. V1 giữ trạng thái duyệt và xuất đúng snapshot. |
| 10 · Từ PDF đến DOCX | API, browser | Upload PDF, xác minh, tính, đổi kịch bản, duyệt và xuất DOCX. Kiểm qua TestClient/SQLite và trình duyệt qua Nginx/PostgreSQL. |

### Demo xuyên suốt trên web local

1. Mở workspace, thêm **hồ sơ mẫu** hoặc tải PDF được phép. Thêm nhiều hồ sơ để thấy trạng thái riêng theo gói.
2. Mở bằng chứng theo trang, xác minh ngưỡng và phạm vi, rồi xác nhận đã rà tất cả điều khoản bắt buộc. Trang scan và điều kiện bắt buộc chưa hỗ trợ vẫn chặn lựa chọn.
3. Điền lịch theo tuần, hợp đồng hiện hữu, định mức và doanh thu. Có thể nạp cấu hình giả định cho PDF mẫu. Kiểm tuần thiếu người/thiết bị và từng khoản dự toán.
4. Tính danh mục. Đọc trạng thái, điều kiện, chi phí, giá sàn và lợi nhuận của gói được xét. Khi thử liên danh, khai consent và phần việc cho các đối tác cần xét.
5. Tăng workload hoặc thay định mức, rồi tính phiên bản mới. Xem thay đổi so với cơ sở. Khi thử rút đối tác, quan sát cùng bộ giải xem xét lại toàn bộ danh mục.
6. Gửi duyệt, duyệt phiên bản rồi tải DOCX. Hoàn tác phiên bản cũ để tạo bản nháp mới và mở lại bản đã duyệt kiểm lịch sử.

Ca A/B/C và X/Y/Z ở mục demo mẫu phục vụ hồi quy. Kết quả pilot, recall điều khoản, đúng trang và ROI trên dữ liệu thực đều `NOT MEASURED`.

## Kế hoạch tích hợp hiện tại

| Mốc | Bàn giao | Trạng thái |
| --- | --- | --- |
| G1 · Audit và hợp đồng | Contract điều khoản, quyết định và nguồn snapshot tại baseline `08dc78b`. | **IMPLEMENTED** |
| G2 · PDF đến điều kiện | Nhiều PDF theo từng gói, dẫn trang, xác minh và truyền đúng phiên bản vào bộ luật. | **TESTED** với PDF có văn bản |
| G3 · Năng lực và dự toán theo tuần | Trừ hợp đồng hiện hữu, giải thích tuần thiếu, tính từ khối lượng và định mức. | **TESTED** với tổng người và thiết bị |
| G4 · Mô phỏng vào bộ giải | Tính nhu cầu, khả thi về SLA và chi phí danh nghĩa trước khi chọn. | **TESTED** với định mức synthetic |
| G5 · Phương án độc lập và liên danh | Chọn chung trong giới hạn từng công ty, tuần, loại tài nguyên và tư cách. Tính lại khi đối tác rút. | **TESTED** với phương án khai tay |
| G6 · Live Control | Khóa/ép chọn giữ ràng buộc cứng, so với bản cơ sở, lưu snapshot và hoàn tác có lịch sử. | **TESTED** local |
| G7 · Duyệt và xuất | Lưu lịch sử theo phiên bản và đối chiếu DOCX với dữ liệu đã duyệt. | **TESTED** local |
| G8 · Nghiệm thu và demo | Kiểm API, trình duyệt, PostgreSQL, hồi quy, cô lập phiên và ca không khả thi. | **TESTED** local với dữ liệu synthetic |
| Pilot dữ liệu | Thu HSMT có quyền, nhãn và định mức. Kiểm OCR, retrieval, trích xuất và cách duyệt trên cùng tập trước khi chọn hướng fine-tuning. | **BLOCKED** bởi dữ liệu và quyền sử dụng |
| Triển khai dùng chung | Thêm tài khoản, tenant, định danh người duyệt, lưu giữ/xóa theo chính sách và đánh giá quyền truy cập. | **NOT IMPLEMENTED** |

## Lịch sử nền tảng

Nhật ký dưới đây lưu bằng chứng theo từng bản trước đợt tích hợp. Xem các mốc và việc còn mở trong [kế hoạch tích hợp hiện tại](#kế-hoạch-tích-hợp-hiện-tại).

### Rà soát giao diện và triển khai · 22/12/2026

- Gom tài liệu về ba file chính, giữ API/data contracts, ADR, dữ liệu, bảo mật và lộ trình. Cấu trúc workspace theo vai trò được chốt ở mốc 23/12 bên dưới.
- README dùng banner sẵn có và SVG pipeline nguyên bản theo phong cách vẽ tay. Sơ đồ ở mốc đó mô tả nhánh PDF, fixture quyết định và phần tích hợp còn dự kiến.
- Kiểm advisory dependency: `npm audit` trên toàn bộ dependency frontend (gồm dev) và `pip-audit` trên dependency production xuất từ uv lock đều không phát hiện lỗ hổng đã biết trong lần chạy này. Kết quả phụ thuộc cơ sở dữ liệu advisory tại thời điểm kiểm, không thay thế kiểm thử bảo mật ứng dụng.
- Kiểm liên kết local: mục tiêu tài liệu/code đều tồn tại; ảnh giao diện được bổ sung khi bản giao diện mới hoàn thiện. SVG hợp lệ theo bộ đọc XML.

#### Bằng chứng bản làm mới

Web đã triển khai: **https://trungnghia1862--bidnexus-ai-web.us-east.modal.run**. Modal workspace `trungnghia1862`, app `bidnexus-ai`, CPU 1 core/RAM 1 GiB, tối đa hai container. Không có GPU, huấn luyện hay Volume. Frontend trên cloud khớp bản nguồn `b8b9239`; các thay đổi tài liệu sau đó không đổi runtime.

| Kiểm tra thực tế | Kết quả |
| --- | --- |
| Backend Python 3.11 | `uv run --locked ruff check .` qua; `uv run --locked python -m pytest -q`: **53 passed**, 12,61 giây. Bao gồm 9 ca origin public/local và 2 ca static hosting mới. |
| Frontend | Lint, typecheck, build qua local. Docker và Modal đều build bằng Node 22; Rollup còn cảnh báo annotation từ Zod nhưng build hoàn tất. |
| Compose sau đổi module | PostgreSQL, FastAPI và Nginx đều healthy sau rebuild. `/ready` trả database `ok`; smoke qua Nginx cổng 8080 qua. |
| Modal HTTP smoke | `python deploy/smoke.py <origin>` qua: HTML/CSP, health, B+C 205 triệu, stress A+C 160 triệu, ép A+B vô nghiệm, Y rút còn XZ, PDF mẫu hai trang và origin ngoài trả 403. |
| Playwright trên Modal | Thao tác form thật: tăng chi phí B, reset, ép chọn vô nghiệm, Y rút, PDF mẫu và multipart upload synthetic trả 200. Tám màn hình ở 390 px không tràn ngang; không có JavaScript `pageerror`. |
| Tài liệu và ảnh | Hai ảnh README chụp từ bản Modal: tổng quan cơ sở và so sánh kịch bản B tăng 70 triệu. SVG hợp lệ, tài liệu local và asset được kiểm liên kết. |
| Review độc lập | Trace deployment phát hiện parser `python -I` không đọc `PYTHONPATH`; đã sửa bằng cài package backend vào image. Live PDF sample/upload xác nhận bản sửa hoạt động. |

`/ready` của Modal trả 503 với PostgreSQL chưa cấu hình. `/health` và demo synthetic hoạt động. Bản này phục vụ hồ sơ mẫu phi nhạy cảm, với kiểm thử hiệu năng thực hiện local.

### Giao diện và Expo Go

Web dùng Be Vietnam Pro cho nội dung và Manrope cho tiêu đề/số liệu. Bản chỉnh tiếp bổ sung bóng nhiều lớp, tab/menu trượt, biểu đồ chuyển dữ liệu, số liệu chuyển giá trị, ánh sáng theo chuột trên khối lợi nhuận và skeleton chờ tải. Sửa specificity CSS để nút phụ giữ đúng màu. Runtime web trên Modal tương ứng commit `478a796`. README bỏ tiêu đề và câu lặp dưới banner. Các quyết định và nguồn tham khảo nằm trong [hướng dẫn thiết kế](DEVELOPMENT.md#thiết-kế-và-nguồn-tham-khảo).

Trên Modal, đã thử 8 màn hình ở 390, 820 và 1280 px, không tràn ngang hay có JavaScript `pageerror` trong lần kiểm. Form thật cho kết quả B+C 205 triệu, tăng chi phí B thì A+C 160 triệu, ép A+B không khả thi và Y rút còn XZ. HTTP smoke qua, gồm PDF mẫu hai trang. Kiểm bàn phím chuyển tab nguồn lực và tăng slider nhân sự, cùng chế độ giảm chuyển động hiển thị ngay số liệu đích. Ảnh tổng quan và kịch bản trong README được chụp lại từ Modal. Frontend lint/typecheck/build qua local và build Node 22 trong image Modal. Backend local có 56 test từ lần bổ sung cấu hình Gemini tùy chọn; đợt chỉnh UI này không đổi backend.

App Expo SDK 58 có bốn tab dùng API demo, font tương ứng với web, bóng nhẹ, nền tab trượt, phản hồi nhấn và haptics. Đã kiểm tra TypeScript, Expo Doctor 20/20 và bundle Android/iOS. Bản xem trước React Native Web gọi API Modal qua cùng origin, tăng chi phí B được 160 triệu, đặt lại 205 triệu, Y rút còn XZ và đọc PDF mẫu hai trang, không có JavaScript `pageerror` trong lần thử. Kiểm chứng render, tốc độ animation và haptics trên điện thoại thật còn chờ.

`npm audit` của app còn 16 cảnh báo dependency bắc cầu (5 moderate, 11 high), gồm chuỗi Expo tooling → plist/minimatch và react-native-svg → css-what. `npm audit fix` tương thích chưa giải quyết hết. Đề xuất `--force` đổi major Expo/SVG nên chưa áp dụng trong đợt chỉnh UI. Cần theo dõi bản vá tương thích trước khi phát hành app production. Kết quả audit frontend bằng 0 không bao gồm app mobile.

### Liquid Glass và chuyển động web · 22/12/2026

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
| Ảnh và tài liệu | Ảnh tổng quan và stress scenario trong README chụp lại từ cloud `4fb0147`, chờ font tải và số đạt đích trước khi chụp. Các liên kết local trong tài liệu thiết kế và Development đều tồn tại; `docs/` giữ ba file Markdown chính. |
| GitHub Actions | [Run 51073179999](https://github.com/solvarhuynh/bidnexus-ai/actions/runs/51073179999) cho nguồn `4fb0147`: backend lint/test, frontend lint/typecheck/build và mobile typecheck/bundle Android/iOS đều thành công. |

Kính web là mô phỏng CSS/SVG, chưa có khúc xạ nền native của Apple. Chưa đo frame rate trên thiết bị yếu hoặc kiểm trực tiếp tùy chọn giảm trong suốt của hệ điều hành; đã kiểm fallback tăng tương phản dùng chung CSS. Phiên bản Motion hiện tại đọc tùy chọn giảm chuyển động lúc khởi tạo, cần reload sau khi đổi tùy chọn. `/ready` trên Modal vẫn trả 503 do chưa cấu hình PostgreSQL; đây là trạng thái đã biết của public synthetic demo. Backend, model và milestone dữ liệu không đổi trong đợt này.

### Skill cho ML và hệ thống · 22/12/2026

Đã khảo sát 12 mục ở nhóm Machine Learning của [mdskills](https://www.mdskills.ai/tags/machine-learning), đối chiếu repo gốc và cài chín skill chọn lọc vào Codex local. Năm skill chính chủ Hugging Face: `trl-training`, `train-sentence-transformers`, `huggingface-datasets`, `huggingface-trackio`, `hf-cli` tại revision `a36995947892afcd42e27f168c9d9962f54ff273`. Bốn skill cộng đồng từ wshobson/agents: `architecture-patterns`, `api-design-principles`, `llm-evaluation`, `python-testing-patterns` tại revision `9b7e23a38c2224c4e5d04bcda73b690a529f9e97`.

Kiểm đầy đủ 52 tệp đã cài, gồm reference và script: Git blob hash khớp tree của hai revision, có frontmatter name/description tương ứng chín skill. Đã đọc hướng dẫn chính và rà các mẫu liên quan đến training, tracking và upload. Không chạy các script training đi kèm. Bỏ qua `ml-pipeline-workflow` thiếu reference/asset tại revision được kiểm.

[DEVELOPMENT](DEVELOPMENT.md#skill-cho-ml-và-hệ-thống) ghi nguồn, lệnh cài tái lập, cách cập nhật revision và ba luồng riêng cho PhoBERT, embedding/reranker, LLM. AGENTS dẫn tới phần này và ghi điều chỉnh public Hub push, cloud tracking, session upload theo phạm vi repo. `docs/` giữ ba file Markdown chính.

Kiểm 33 liên kết local trong ba tài liệu thay đổi đều tồn tại, gồm heading đích; `git diff --check` qua. Không chạy lại test/build ứng dụng cho thay đổi hướng dẫn và tài liệu này.

Đợt này chỉ cài hướng dẫn và cập nhật tài liệu: chưa cài dependency ML vào ứng dụng, chưa train, chưa cấp GPU, chưa upload dataset/model/metrics và chưa tạo điểm benchmark. Chờ dataset có quyền sử dụng, nhãn và split trước milestone mô hình. Runtime web/app và bản deploy giữ nguyên.

### Font viết tay cho pipeline · 22/12/2026

[pipeline.svg](assets/pipeline.svg) dùng Excalifont Regular từ Excalidraw revision `ef83808fcbf0824361c656df229b41ba2d5bb9a4`. Đã đối chiếu Git blob của font, chuyển chữ thành vector với glyph dùng lại qua tham chiếu nội bộ; SVG tự chứa, không phụ thuộc Segoe Print/Comic Sans hay font tải ngoài. Metadata giữ nguồn, tác giả và SIL Open Font License 1.1; title/description và nhãn `aria-label` giữ nội dung truy cập được. Tăng nhẹ cỡ chữ, tách dòng portfolio/partners và thêm nền cho chú thích đường nối để dễ đọc.

Đã kiểm XML và tham chiếu nội bộ; Playwright render đủ 37 nhãn, không có nhãn vượt canvas 1440 × 760. Đã xem ảnh thực tế ở chế độ SVG nhúng qua `<img>` giống README, chữ viết tay hiển thị đầy đủ. Thay đổi chỉ thuộc asset/tài liệu nên không chạy lại test/build ứng dụng.

### Xanh lá, banner và kính mờ · 22/12/2026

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

### Tách thư mục ứng dụng và chỉnh bố cục · 22/12/2026

Đợt này tách ứng dụng full-stack thành backend, web và app Expo. Mốc 23/12 dưới đây chốt đường dẫn và ownership hiện hành. `GUIDE.md` là tài liệu học và luyện phỏng vấn cá nhân, được Git bỏ qua.

Web dùng xanh rừng trầm, quầng nền sage và sidebar kính mờ. Các tổ hợp liên danh có thẻ riêng. Các màn hình so sánh dùng hai thẻ bo góc, có khoảng cách và xếp dọc khi vùng nội dung hẹp. Hai ô chọn PDF và nhập từ khóa có cùng chiều cao 46 px và bán kính 9 px. Banner dùng xám bạc với một chút xanh sage, giữ 46 frame và timing. Zod được cấu hình `jitless` trước khi khởi tạo schema để bỏ probe `eval` dưới CSP.

| Kiểm tra | Bằng chứng |
| --- | --- |
| Backend và Compose | Ruff và 56 test Python qua. PostgreSQL, FastAPI và Nginx healthy; `/ready` trả `database: ok`. Smoke qua Nginx kiểm frontend assets, CSP, nghiệp vụ và PDF. |
| Web | ESLint, TypeScript và Vite build qua. Playwright kiểm luồng PDF mẫu, upload PDF, mở bằng chứng, các thẻ liên danh, mô phỏng, danh mục, kịch bản và báo cáo ở 390, 820 và 1440 px trên Docker và Modal. Kiểm hai ô PDF cùng kích thước, khoảng cách giữa thẻ, kết quả 205/160 triệu, A+B cần 14/có 12 người và Y rút còn X+Z. Không có lỗi JavaScript hay vi phạm CSP trong lượt chạy cuối. |
| App Expo | TypeScript, bundle Android và iOS qua. Render, thao tác và haptics trên điện thoại thật còn chờ kiểm. Audit còn 16 advisory dependency (5 moderate, 11 high). |
| Deploy và tài liệu | [Modal](https://trungnghia1862--bidnexus-ai-web.us-east.modal.run) `v10`, mã runtime `920434c`, entry `index-BWkQuKmA.js` và CSS `index-wDGbaY6o.css`. Smoke public qua, hai ảnh README chụp lại từ bản này. `docs/` có ba Markdown chính. |

Public demo trên Modal dùng dữ liệu giả lập. `/ready` trả 503 với `database: not_configured`; bản Compose local đã kiểm kết nối PostgreSQL.

### Workspace theo thành viên · 23/12/2026

Backend chuyển mã nguồn và test vào ba workspace sở hữu riêng. `backend/ai/src/` chứa bộ đọc và truy xuất PDF, `backend/decision-engine/src/` chứa thuật toán tối ưu và mô phỏng, còn `backend/full-stack/src/` chứa FastAPI, cấu hình và tích hợp dữ liệu. FastAPI phụ thuộc vào hai package nghiệp vụ và các schema dùng chung tại `backend/common/`. Một lockfile uv quản lý cả backend. React và Expo nằm tại `frontend/web/` và `frontend/app/`.

| Kiểm tra | Bằng chứng |
| --- | --- |
| Backend và Compose | Ruff và 56 test qua. PostgreSQL, FastAPI và Nginx khởi động healthy từ cấu trúc mới. Smoke xác nhận tài nguyên web, kết quả tối ưu và PDF mẫu hai trang. |
| Luồng web qua Compose | Chromium kiểm mẫu và upload PDF qua tiến trình Python riêng, liên danh và mô phỏng tại 390, 820 và 1440 px. Các ca 205/160 triệu, ép A+B và Y rút đều qua. |
| Frontend và Expo | ESLint và Vite build kèm TypeScript qua. Expo typecheck và xuất bundle Android/iOS qua. Chưa kiểm trên điện thoại thật. |
| Modal | Bản `v11` build và cài bốn package backend. Smoke public xác nhận tài nguyên web, kết quả tối ưu và PDF. Demo public tiếp tục dùng dữ liệu giả lập, còn readiness với PostgreSQL đã kiểm trên Compose. |
