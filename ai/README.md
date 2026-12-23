# ai/ · Thành viên 1

Workspace này trả lời câu hỏi **"HSMT này đòi gì, ở trang nào, và mình có khả năng trúng bao nhiêu?"**. Nó gánh nhóm tiêu chí Phương pháp AI (V1, 25 điểm) và Năng lực và hiệu quả AI (V2, 25 điểm).

| Thư mục | Nội dung |
| --- | --- |
| [src/bidnexus_ai/documents.py](src/bidnexus_ai/documents.py) | Đọc PDF trong tiến trình con có giới hạn tài nguyên, checksum, văn bản theo trang, cờ OCR, gợi ý điều khoản bằng regex và từ khóa |
| [src/bidnexus_ai/extraction.py](src/bidnexus_ai/extraction.py) | Trích điều khoản bằng LLM (adapter Gemini), chỉ nhận khi đoạn trích khớp đúng trang và chứa ngưỡng |
| [src/bidnexus_ai/ocr.py](src/bidnexus_ai/ocr.py) | Adapter SmartReader, cấu hình bằng biến môi trường. Định dạng gọi thật chờ tài liệu của BTC |
| [src/bidnexus_ai/restrictive.py](src/bidnexus_ai/restrictive.py) | 8 luật gắn cờ điều khoản có thể hạn chế cạnh tranh, kèm nháp đề nghị làm rõ |
| [src/bidnexus_ai/win_model.py](src/bidnexus_ai/win_model.py) | Hồi quy logistic cho P(win), chặn cột rò rỉ, AUC/Brier/hiệu chỉnh, loader dữ liệu Việt Nam |
| [eval/paraguay_win.py](eval/paraguay_win.py) | Benchmark phương pháp trên Paraguay DNCP |
| [tests/](tests/) | Parser, PDF mẫu, trích điều khoản, OCR, cờ hạn chế, P(win) |
| [eval/](eval/) | [Schema manifest thực nghiệm](eval/experiment.schema.json); thêm script đo vào đây |

## Hiện có

Luồng web dùng parser `pypdf`, regex và từ khóa. Mọi điều khoản trích ra đều ở trạng thái `UNVERIFIED` cho tới khi người dùng xác minh tại đúng trang nguồn. Cờ hạn chế đã nối vào API và web.

Bước LLM và OCR có mã và test nhưng **chưa nối vào API**. Gemini đã chạy thử trên một PDF tổng hợp hai trang.

P(win) trên Paraguay (4.069 lượt huấn luyện, 798 lượt kiểm tra, chia theo thời gian): AUC 0,554, Brier 0,2569, baseline 0,2474. Kết quả yếu, không dùng làm bằng chứng chất lượng. Dữ liệu Việt Nam mới có 3 gói đủ giá, dưới mức tối thiểu 30 gói để huấn luyện.

## Việc cần làm cho vòng thi

1. **OCR bằng SmartReader.** Khớp adapter với tài liệu của BTC rồi nối vào API. Gọi VNPT SmartReader cho trang `needs_ocr`. Giữ số trang và tọa độ để vẫn dẫn được nguồn.
2. **Nối trích xuất bằng LLM vào API.** Mỗi điều khoản trả ra `VerifiedRequirement`, kèm đoạn trích nguyên văn và số trang. Chỉ chấp nhận kết quả khi đoạn trích khớp văn bản của đúng trang. Mọi kết quả khác bị loại kèm lý do. Regex hiện tại làm baseline để so sánh.
3. **Hoàn thiện cờ hạn chế cạnh tranh.** Bản đầu đã chạy. Còn thiếu đối chiếu mẫu TT 79/2025, luật về giới hạn địa bàn và người làm pháp lý duyệt ngưỡng. Gắn cờ các yêu cầu vượt quy mô gói, chẳng hạn số nhân sự hoặc thiết bị quá mức. Đây là trường hợp Luật Đấu thầu 2023 Điều 44 khoản 3 cấm. Hệ thống soạn sẵn bản nháp đề nghị làm rõ hoặc kiến nghị, người dùng quyết định có gửi hay không.
4. **Mô hình xác suất trúng `P(win | giá, đối thủ, bên mời thầu, ngành)`.**
   - Dữ liệu là biên bản mở thầu và KQLCNT công khai trong [data/market/](../data/market/README.md).
   - Baseline là hồi quy logistic trên tỉ lệ `giá dự thầu / giá gói thầu`, số nhà thầu kỳ vọng và lịch sử của bên mời thầu. Không dùng số nhà thầu tham dự thực tế vì lúc nộp chưa biết. Sau đó thử gradient boosting.
   - Đầu ra là đường cong `P(win)` theo mức giá, chuyển cho `decision/`.
5. **Đo chất lượng.**
   - Phần trích xuất đo recall điều khoản bắt buộc, độ đúng trang nguồn và F1 theo trường.
   - Phần dự đoán đo AUC, Brier và đường cong hiệu chỉnh.
   - Chia tập theo gói thầu và ghi số mẫu. Không dùng dữ liệu synthetic thay ground truth.

## Hợp đồng với workspace khác

- **Đầu ra cho `product/api`:** `DocumentAnalysis` và `VerifiedRequirement` ([contracts/](../contracts/src/bidnexus_contracts/requirements.py)).
- **Đầu ra cho `decision/`:** đường cong xác suất trúng theo mức giá. Schema sẽ thêm vào `contracts/` khi chốt.

```powershell
uv run --locked --all-packages pytest ai/tests contracts/tests -q   # từ gốc repo, hoặc: make check-ai
```
