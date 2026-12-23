# Kế hoạch thực hiện

Cập nhật 23/12/2026. Đây là điểm tiếp tục nếu session bị ngắt. Đánh `[x]` khi xong và ghi commit.

**Cách chạy tiếp:**
- Mở Claude Code ở `d:\VNPT\bidnexus` và nói: *"đọc docs/plan.md và chạy tiếp các mục chưa xong"*.
- Nếu workflow đang chạy dở trong cùng session, Claude dùng `resumeFromRunId` để không làm lại phần đã xong.

## Đợt A · Nền tảng (đã xong)

- [x] Tái cấu trúc thành `contracts/ ai/ decision/ product/`. 69 test đạt (commit `a4a099c`).
- [x] Sắp xếp Data Starter vào `data/`.
- [x] Tải dữ liệu ngoài bằng `data/fetch_external.py`.
- [x] Thêm `numpy` cho `ai/`.

## Đợt B · Nhóm agent (song song, mỗi agent một vùng file)

| # | Vai | Bàn giao | File sở hữu | Trạng thái |
| --- | --- | --- | --- | --- |
| B1 | Decision | `overbooking.py`: chọn (gói, mức giá) tối đa lãi kỳ vọng, P(vỡ năng lực theo tuần) ≤ α bằng SAA trên CP-SAT, có phương án dự phòng. Hồi quy: P(win)=1 cho lại B+C 205 triệu | `decision/src/bidnexus_decision/overbooking.py`, `decision/tests/test_overbooking.py` | [ ] |
| B2 | AI · xác suất trúng | `win_model.py`: logistic regression bằng numpy, đường cong P(win) theo tỉ lệ giá. Loader Paraguay DNCP, eval AUC/Brier chia theo thời gian. Loader `data/market/bids.csv` | `ai/src/bidnexus_ai/win_model.py`, `ai/eval/paraguay_win.py`, `ai/tests/test_win_model.py` | [ ] |
| B3 | AI · đọc HSMT | `extraction.py`: giao diện LLM provider, bộ kiểm trích dẫn đúng trang (sai thì `UNKNOWN`), adapter Gemini và SmartReader cấu hình bằng env. `restrictive.py`: phát hiện điều khoản hạn chế cạnh tranh (Luật 22/2023 Đ44.3) | `ai/src/bidnexus_ai/extraction.py`, `restrictive.py`, `ocr.py`, tests tương ứng | [ ] |
| B4 | BA · proposal | Proposal V1 song ngữ theo 6 nhóm tiêu chí, bản `.md` và `.docx` | `docs/proposal/` | [ ] |
| B5 | Product | API cho overbooking, đường cong giá, cờ hạn chế. Màn web "Rủi ro danh mục" | `product/api/src/bidnexus_api/api/opportunities.py`, `product/web/src/app/Risk*.tsx` | [ ] sau B1–B3 |
| B6 | Review | ruff, pytest, web lint/typecheck/build, rà diff, sửa lỗi, cập nhật README workspace và `progress.md` | toàn repo | [ ] cuối |

## Đợt C · Cần bạn làm (Claude không tự làm được)

| Việc | Vì sao | Hạn |
| --- | --- | --- |
| Nộp đăng ký + proposal V1 trên cổng BTC | Cần tài khoản đội | **26/12** |
| Lấy API key và tài liệu SmartReader / SmartBot từ BTC, điền vào `.env` | Adapter B3 đang chờ endpoint thật | Vòng 2 |
| Khóa Gemini hoặc LLM khác (`GEMINI_API_KEY`) nếu muốn chạy trích xuất thật | Không có khóa thì chỉ chạy được provider giả trong test | 26/12 nếu muốn số đo |
| Tải E-HSMT và webform của 32 mã TBMT trong `data/tenders/manifest.csv` từ muasamcong (Client Agent, Windows) | Cổng cần thao tác người, cấm quét tự động | 30/12 |
| Xin giá dự thầu của bên trượt: mua xuất Excel DauThau.info (kiểm quyền dùng) hoặc chép biên bản mở thầu | `bids.csv` chưa có giá bên trượt nên chưa fit được P(win) Việt Nam | 30/12 |
| Gắn nhãn ≥ 10 HSMT theo `data/tenders/README.md`, hai người chéo | Cần người đọc pháp lý | 01/01 |
| Phỏng vấn 3–5 người làm thầu theo `data/interviews/guide.md` | Xác thực vấn đề (10 điểm V1) | 26/12: 3 cuộc |
| Đóng terminal hoặc VS Code đang giữ `d:\VNPT\bidnexus-ai\...` rồi xóa thư mục rỗng đó | Bị khóa bởi tiến trình khác | Bất kỳ |
| Push nhánh `restructure/team-workspaces` và mở PR | Thao tác ra ngoài, chờ bạn duyệt | Khi sẵn sàng |
| Deploy lại Modal | Đường dẫn deploy đã đổi, chưa thử | Trước 02/01 |

## Đợt D · Vòng 2 (sau Top 20)

- [ ] Fit P(win) trên dữ liệu VN đủ lớn, báo AUC và Brier trên tập giữ riêng.
- [ ] Đo recall điều khoản và độ đúng trang trên các HSMT đã gắn nhãn, so LLM với regex.
- [ ] Demo public có đăng nhập và tenant (thay `WORKSPACE_LOCAL_ONLY`).
- [ ] SmartBot hỏi đáp HSMT có trích trang.
- [ ] Video demo 3–4 phút, kịch bản chung kết.
