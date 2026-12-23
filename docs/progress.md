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

- Đợt B ngày 23/12/2026. Overbooking, cờ điều khoản hạn chế và màn `/#risk` đã chạy qua API và web local với đường cong giá giả định. Mặc định (12 người, α 5%): nộp vừa sức chọn 4 gói, lãi kỳ vọng 72,4 triệu VND. Overbooking chọn 6 gói, 92,8 triệu, xác suất thiếu người 3,68% trên 5.000 kịch bản độc lập. Chromium không báo lỗi console, không tràn ngang ở 390, 820 và 1440 px. Tổng 122 test: `ai` và `contracts` 41, `decision` 27, `product/api` 54. Ruff, web lint, typecheck và Vite build đạt.
- P(win) trên Paraguay, chia theo thời gian, 798 lượt kiểm tra: AUC 0,554, Brier 0,2569 so với 0,2474 của baseline. Kết quả yếu và chỉ dùng để kiểm mã. P(win) Việt Nam vẫn `NOT MEASURED`.
- Bộ đọc PDF giới hạn 4 giây mỗi tệp. Khi CPU máy phát triển ở 100%, 6 test nạp PDF lúc đạt lúc nhận mã 413. Chúng đạt hết khi nới giới hạn lên 30 giây trong bộ nhớ, và đạt với giới hạn gốc khi máy rảnh. Cần đo lại giới hạn này trên máy chủ demo.
- Overbooking dừng theo khối lượng tính (`SOLVER_WORK_LIMIT`) thay vì theo giây. Trước đó, giới hạn 2 giây làm cùng một đầu vào ra hai danh mục khác nhau khi máy tải nặng.
- Đợt C ngày 23/12/2026. Gemini `gemini-3.1-flash-lite` trả 6 trích dẫn khớp trang cho PDF tổng hợp 2 trang qua adapter. Qua Playwright đã tải 4 PDF xuất webform E-GP và đối chiếu 9 lượt mở thầu của 3 gói. Có 19 nhãn nháp trên 5 hồ sơ, đang chờ duyệt chéo. Lần chạy pytest sau cùng của đợt này đạt 122 test. Xem [kế hoạch Đợt C](plan.md#đợt-c--tích-hợp-dịch-vụ-và-thu-dữ-liệu).
- Kiểm bằng Playwright trên web và API local tại `/#risk`. Thay nhân sự từ 12 lên 13, API tính lại trả HTTP 200 và giao diện nhận mức 13. Nút Đặt lại hiển thị lại kết quả cho 12 người. Web lint, typecheck và Vite build đạt.

- Làm mới giao diện web 23/12/2026 ([DESIGN.md](../product/web/DESIGN.md)): sidebar kính mở khi rê chuột, vùng thả PDF, tiến độ xác minh, khối kết quả đặt cạnh phê duyệt. Lint, typecheck và Vite build đạt. Chromium headless với API local và SQLite đi hết luồng hồ sơ mẫu, xác minh, V1, V2 (workload 240 → 300), duyệt và tải DOCX; không lỗi console, không tràn ngang ở 390, 820 và 1440 px. Chưa kiểm lại qua Compose/Nginx, Firefox và Safari.
- Triển khai lại Modal 23/12/2026: bản đầu lỗi khởi động vì `modal_app.py` tính gốc repo theo độ sâu thư mục khi chạy trong container; đã sửa bằng `modal.is_local()`. `smoke.py` trên URL production đạt, baseline 205.000.000 VND và PDF 2 trang.
- Ruff và **69 test backend đạt** trong lần kiểm cuối (33,33 giây), gồm 6 ca API workspace. Web lint, typecheck, Vite build và Expo typecheck đều đạt. Vite còn hai cảnh báo annotation của Zod.
- Trong lần đo SQLite/TestClient, 2 PDF synthetic mất **1,706 và 1,620 giây/tệp**, thông lượng tuần tự **0,588 tệp/giây**. Tính lần đầu **22,559 ms**, tính lại **15,264 ms**, gồm thời gian tối ưu tương ứng **14,249 ms** và **1,616 ms**. Workload 480 → 640 làm giá sàn **67.075.000 → 87.475.000 VND**, với 0 vi phạm trong các ràng buộc được kiểm. Phạm vi phép đo là máy cục bộ và hai PDF mẫu.
- Browser Compose qua Nginx: multipart PDF 201, provenance và checksum đúng, 6 điều khoản xác minh, `READY_FOR_EVALUATION`, định mức UI 500.000 VND/giờ, V1 `APPROVED`, DOCX 200 với ZIP magic hợp lệ. Truy cập DOCX không có cookie trả `WORKSPACE_SESSION_REQUIRED`. Ở 390 px, `scrollWidth` là 375 và các bảng cuộn trong container.
- Lần kiểm Chromium qua Compose với PostgreSQL: workload 240 → 300 đưa giá sàn từ 315.000.000 lên 318.500.000 VND theo định mức của ca trình duyệt. Hoàn tác V1 tạo V3 `DRAFT`; DOCX tải sau hoàn tác vẫn chứa đúng phiên bản V1 đã duyệt và tên gói vừa nhập. Trang không tràn ngang ở 390 px, không phát sinh `pageerror`.
- `python product/deploy/smoke.py http://127.0.0.1:18080` đạt với asset build mới, baseline synthetic 205.000.000 VND và PDF 2 trang.
- [Sơ đồ pipeline](assets/pipeline.svg) đã kiểm đủ 37 nhãn vector trong Chromium và hiển thị được khi nhúng bằng thẻ ảnh trong README.

## Kịch bản chấp nhận

Các ca dùng PDF hoặc [fixture synthetic](../data/synthetic/demo-cases.json). Bằng chứng nằm trong [test tích hợp API](../product/api/tests/integration/test_workspace_api.py) và [test Decision Engine](../decision/tests/).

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

## Lịch sử

Nhật ký từng đợt trước khi tái cấu trúc theo thành viên nằm ở [archive/progress-history.md](archive/progress-history.md). Đường dẫn trong nhật ký là đường dẫn cũ (`backend/`, `frontend/`, `deploy/`).
