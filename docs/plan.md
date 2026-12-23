# Kế hoạch thực hiện

Cập nhật 23/12/2026. Xem các mục đang mở và bằng chứng trong [progress.md](progress.md) khi tiếp tục công việc. Đánh `[x]` khi nghiệm thu xong.

## Đợt A · Nền tảng (đã xong)

- [x] Tái cấu trúc thành `contracts/ ai/ decision/ product/`. 69 test đạt (commit `a4a099c`).
- [x] Sắp xếp Data Starter vào `data/`.
- [x] Tải dữ liệu ngoài bằng `data/fetch_external.py`.
- [x] Thêm `numpy` cho `ai/`.

## Đợt B · Mô hình, bộ giải và tích hợp sản phẩm

| # | Vai | Bàn giao | File sở hữu | Trạng thái |
| --- | --- | --- | --- | --- |
| B1 | Decision | `overbooking.py`: chọn (gói, mức giá) tối đa lãi kỳ vọng, P(vỡ năng lực theo tuần) ≤ α bằng SAA trên CP-SAT, có phương án dự phòng. Hồi quy: P(win)=1 cho lại B+C 205 triệu | `decision/src/bidnexus_decision/overbooking.py`, `decision/tests/test_overbooking.py` | [x] 8 test overbooking trong bộ 27 test decision. Mặc định 1.000 kịch bản |
| B2 | AI · xác suất trúng | `win_model.py`: logistic regression bằng numpy, đường cong P(win) theo tỉ lệ giá. Loader Paraguay DNCP, eval AUC/Brier chia theo thời gian. Loader `data/market/bids.csv` | `ai/src/bidnexus_ai/win_model.py`, `ai/eval/paraguay_win.py`, `ai/tests/test_win_model.py` | [x] Mã, test và benchmark. Paraguay AUC 0,554, Brier thua baseline. Việt Nam chưa đủ dữ liệu |
| B3 | AI · đọc HSMT | `extraction.py`: giao diện LLM provider, bộ kiểm trích dẫn đúng trang (sai thì `UNKNOWN`), adapter Gemini và SmartReader cấu hình bằng env. `restrictive.py`: phát hiện điều khoản hạn chế cạnh tranh (Luật 22/2023 Đ44.3) | `ai/src/bidnexus_ai/extraction.py`, `restrictive.py`, `ocr.py`, tests tương ứng | Một phần. Cờ hạn chế đã lên API và web. Gemini có smoke test nhưng chưa nối API. SmartReader chờ thông tin tích hợp |
| B4 | BA · proposal | Proposal V1 song ngữ theo 6 nhóm tiêu chí, bản `.md` và `.docx` | `docs/proposal/` và `artifacts/proposal/BidNexus-AI-Proposal-V2-VI-EN.docx` | [x] Hai bản Markdown đã khớp mã. DOCX dựng bằng `docs/proposal/build_docx.py`, đã xem từng trang qua Word |
| B5 | Product | API cho overbooking, đường cong giá, cờ hạn chế. Màn web "Rủi ro danh mục" | `product/api/src/bidnexus_api/api/opportunities.py`, `product/web/src/app/Risk*.tsx` | [x] Màn `/#risk` và kiểm tra điều khoản hạn chế trong hồ sơ. Dữ liệu giả định |
| B6 | Review | ruff, pytest, web lint/typecheck/build, rà diff, sửa lỗi, cập nhật README workspace và `progress.md` | toàn repo | [x] Xem [progress.md](progress.md) |

## Đợt C · Tích hợp dịch vụ và thu dữ liệu

| Việc | Trạng thái | Mốc |
| --- | --- | --- |
| Đăng ký đội và nộp proposal | Hoãn theo yêu cầu của đội vì còn thiếu thành viên. DOCX song ngữ đã dựng cục bộ, chưa nộp. | 26/12 |
| API SmartReader và SmartBot | Đã mở console chính thức bằng Playwright. Tài liệu tích hợp SmartReader yêu cầu đăng nhập. SmartBot có thông số công khai nhưng chưa có đặc tả endpoint/token. Chờ quyền truy cập và thông tin tích hợp do BTC cấp. | Vòng 2 |
| Gemini | Smoke test thành công với `gemini-3.1-flash-lite` trên PDF tổng hợp hai trang. Sáu ứng viên có trích dẫn khớp trang và giữ `UNVERIFIED`. Kết quả chỉ kiểm adapter. | 26/12 |
| E-HSMT và webform | Đã tải PDF xuất từ webform của 4/32 mã và kiểm phiên bản trên trang đầu. Manifest ghi đường dẫn cục bộ. File đính kèm của gói thử báo lỗi khi tải chung. Tải riêng và xuất Excel yêu cầu đăng nhập E-GP. Còn 28 mã chờ thu. | 30/12 |
| Giá mở thầu | Đã đối chiếu 9 lượt của 3 gói với biên bản E-GP, gồm 6 lượt trượt đã ghép với KQLCNT. Lưu ở `data/market/private/bids.csv`. Chưa đủ dữ liệu để fit P(win) Việt Nam. | 30/12 |
| Gắn nhãn ≥ 10 HSMT và duyệt chéo | Có 19 nhãn nháp của 5 hồ sơ (4 E-HSMT và 1 HSMT scan TNH ngoài manifest) trong `artifacts/tender-review/`. Chưa có hồ sơ nào được duyệt chéo. | 01/01 |

Mỗi PDF cục bộ có `v1.source.json` cạnh bản gốc với URL, mã phiên bản, SHA-256 và trạng thái quyền sử dụng. Bản PDF xuất webform được ghi ở cả `pdf_path` và `webform_path` vì hai trường trỏ đến cùng một tệp. Các nhãn pháp lý và split vẫn để trống cho lượt duyệt tiếp theo.

Tracker phỏng vấn hiện chưa có biên bản. Bản demo Modal hiện có trả HTTP 200 ở `/health` khi kiểm bằng Playwright. PDF gốc, giá mở thầu và nhãn nháp được lưu cục bộ ngoài Git.

## Đợt D · Vòng 2 (sau Top 20)

- [ ] Fit P(win) trên dữ liệu VN đủ lớn, báo AUC và Brier trên tập giữ riêng.
- [ ] Đo recall điều khoản và độ đúng trang trên các HSMT đã gắn nhãn, so LLM với regex.
- [ ] Demo public có đăng nhập và tenant (thay `WORKSPACE_LOCAL_ONLY`).
- [ ] SmartBot hỏi đáp HSMT có trích trang.
- [ ] Video demo 3–4 phút, kịch bản chung kết.
