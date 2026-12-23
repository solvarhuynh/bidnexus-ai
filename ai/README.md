# ai/ · Thành viên 1

Workspace này trả lời câu hỏi **"HSMT này đòi gì, ở trang nào, và mình có khả năng trúng bao nhiêu?"**. Nó gánh nhóm tiêu chí Phương pháp AI (V1, 25 điểm) và Năng lực và hiệu quả AI (V2, 25 điểm).

| Thư mục | Nội dung |
| --- | --- |
| [src/bidnexus_ai/documents.py](src/bidnexus_ai/documents.py) | Đọc PDF trong tiến trình con có giới hạn tài nguyên, checksum, văn bản theo trang, cờ OCR, gợi ý điều khoản bằng regex và từ khóa |
| [tests/](tests/) | Parser, PDF mẫu, trích điều khoản |
| [eval/](eval/) | [Schema manifest thực nghiệm](eval/experiment.schema.json); thêm script đo vào đây |

## Hiện có

Hiện có bộ parser `pypdf`, regex và từ khóa. Mọi điều khoản trích ra đều ở trạng thái `UNVERIFIED` cho tới khi người dùng xác minh tại đúng trang nguồn. `OCRProvider` là điểm cắm OCR. Repo chưa có lời gọi LLM hay OCR thật.

## Việc cần làm cho vòng thi

1. **OCR bằng SmartReader.** Cài `OCRProvider` gọi VNPT SmartReader cho trang `needs_ocr`. Giữ số trang và tọa độ để vẫn dẫn được nguồn.
2. **Trích xuất có cấu trúc bằng LLM.** Mỗi điều khoản trả ra `VerifiedRequirement`, kèm đoạn trích nguyên văn và số trang. Chỉ chấp nhận kết quả khi đoạn trích khớp văn bản của đúng trang. Mọi kết quả khác giữ `UNKNOWN`. Regex hiện tại làm baseline để so sánh.
3. **Phát hiện điều khoản hạn chế cạnh tranh.** Gắn cờ các yêu cầu vượt quy mô gói, chẳng hạn số nhân sự hoặc thiết bị quá mức. Đây là trường hợp Luật Đấu thầu 2023 Điều 44 khoản 3 cấm. Hệ thống soạn sẵn bản nháp đề nghị làm rõ hoặc kiến nghị, người dùng quyết định có gửi hay không.
4. **Mô hình xác suất trúng `P(win | giá, đối thủ, bên mời thầu, ngành)`.**
   - Dữ liệu là biên bản mở thầu và KQLCNT công khai trong [data/market/](../data/market/README.md).
   - Baseline là hồi quy logistic trên tỉ lệ `giá dự thầu / giá gói thầu`, số nhà thầu tham dự và lịch sử của bên mời thầu. Sau đó thử gradient boosting.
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
