# Giải thích dữ liệu

Kiểm trực tiếp trên file ngày 23/12/2026. Tài liệu này trả lời ba câu: mỗi bộ dữ liệu là gì, dùng vào đâu, và đã đủ dùng chưa. Cách tải lại nằm ở [README.md](README.md), căn cứ nguồn nằm ở [SOURCES.md](SOURCES.md).

## Tóm tắt

Kho dữ liệu đủ để **chạy demo và kiểm phương pháp**, chưa đủ để **nói mô hình đúng trên thị trường Việt Nam**.

| Bộ dữ liệu | Thật hay giả lập | Dùng cho | Đủ chưa |
| --- | --- | --- | --- |
| [synthetic/](synthetic/) | Giả lập | Demo, test hồi quy | Đủ |
| [market/](market/) | Thật, Việt Nam | Xác suất trúng theo giá | **Chưa.** 3 gói đủ giá mọi nhà thầu, cần ít nhất 30 |
| [tenders/](tenders/) | Thật, Việt Nam | Đo độ đúng khi đọc HSMT | **Chưa.** 5 hồ sơ, 19 nhãn nháp, 0 nhãn đã duyệt chéo |
| [interviews/](interviews/) | Mẫu trống | Xác thực vấn đề | **Chưa.** 0 cuộc |
| `external/legal/` | Thật, Việt Nam | Căn cứ pháp lý | Đủ |
| `external/vibidlqa/` | Thật, Việt Nam | Kiểm trợ lý hỏi đáp | Đủ, cần lọc phần dựa trên luật cũ |
| `external/paraguay-dncp/` | Thật, Paraguay | Kiểm mã của mô hình xác suất trúng | Đủ để kiểm mã, không thay được dữ liệu Việt Nam |
| `external/bidcorpus-gold/` | Thật, Brazil | Tham khảo cách phân loại điều khoản | Chưa dùng tới |

`external/` và PDF gốc nằm ngoài Git. Máy mới cần chạy `python data/fetch_external.py --large`.

## Dữ liệu đi vào hệ thống ở đâu

```text
tenders/  PDF hồ sơ mời thầu ──► ① Đọc HSMT ─────────► điều khoản + số trang
market/   giá từng nhà thầu ───► ② Xác suất trúng ───► mỗi mức giá, bao nhiêu % trúng
market/templates/  người, máy, định mức của doanh nghiệp ─┐
                                                          ▼
                        ①② ─────────────► ③ Chọn danh mục ► nộp gói nào, giá nào
```

Bộ `synthetic/` thay chỗ cho cả ba đầu vào khi demo.

## 1. `synthetic/`: dữ liệu giả lập

**[demo-cases.json](synthetic/demo-cases.json)** là các ca có đáp án biết trước. Test dùng chúng để phát hiện thuật toán bị hỏng.

| Gói | Doanh thu | Chi phí | Lãi | Người cần |
| --- | --- | --- | --- | --- |
| A | 600 triệu | 510 triệu | 90 triệu | 8 |
| B | 450 triệu | 315 triệu | 135 triệu | 6 |
| C | 350 triệu | 280 triệu | 70 triệu | 4 |

Đội có 12 người. Chọn B+C dùng 10 người, lãi 205 triệu. A+B cần 14 người nên không làm được. File còn có ca liên danh X/Y/Z cho gói D.

Khóa `risk` trong cùng file nuôi màn "Rủi ro danh mục": đội 12 người, 3 tuần, 8 gói G1–G8, mỗi gói có ba mức giá.

| Mức giá | Giá dự thầu / giá gói | Xác suất trúng giả định |
| --- | --- | --- |
| Cao | 95% | 18% |
| Giữa | 88% | 32% |
| Thấp | 80% | 48% |

Ba xác suất này do nhóm đặt, không đo từ thị trường. Đây là chỗ sẽ thay bằng mô hình khi có đủ dữ liệu ở mục 2.

**[generated-demo.json](synthetic/generated-demo.json)** có 20 doanh nghiệp, 8 gói và 5 tình huống bất lợi, sinh từ seed `20261222`. Chạy lại cùng seed cho đúng file cũ.

Không dùng số từ thư mục này để nói về thị trường hay độ chính xác.

## 2. `market/`: kết quả đấu thầu thật

**[packages.csv](market/packages.csv)** có mỗi dòng một gói. **[bids.csv](market/bids.csv)** có mỗi dòng một nhà thầu trong một gói. Hai file nối với nhau bằng `ma_tbmt`.

| Mã TBMT | Nơi | Giá gói (triệu) | Giá trúng (triệu) | Giá trúng / giá gói | Số nhà thầu |
| --- | --- | --- | --- | --- | --- |
| IB2600281240-00 | Hà Nội | 505 | 484 | 0,957 | 2 |
| IB2600365513-01 | TP.HCM | 4.190 | 2.585 | 0,617 | 3 |
| IB2500022110-00 | Hà Nội | 1.505 | 1.094 | 0,727 | 4 |
| IB2500190506-00 | Hà Nội | 85.852 | 59.000 | 0,687 | 3 |
| IB2600069533-00 | Hà Nội | 1.657 | 1.655 | 0,999 | 2 |
| IB2500112112-00 | Đà Nẵng | 456 | 385 | 0,845 | 3 |
| IB2600391710-00 | TP.HCM | 417 | 340 | 0,816 | 3 |
| IB2500200824-00 | TP.HCM | 15.483 | 12.526 | 0,809 | 3 |

**Nói được gì từ mẫu này:**
- Có 8 gói và 23 lượt dự thầu, gồm 8 trúng và 15 trượt.
- Giá trúng dao động từ 62% đến gần 100% giá gói, trung vị 81%. Biên đặt giá rất rộng.

**Chưa nói được gì:**
- Muốn học "giá này trúng bao nhiêu phần trăm" phải có giá của cả bên trượt. Biết mỗi giá của người thắng thì không có gì để so.
- Mới có 3 gói đủ giá mọi nhà thầu: 9 lượt, trong đó 6 lượt trượt. Số này nằm ở `market/private/bids.csv`, ngoài Git. Trong `bids.csv`, cột `gia_du_thau_vnd` vẫn để trống cả 23 dòng.
- Trong 3 gói đó, người trúng là người bỏ giá thấp nhất ở 2 gói. Giá quan trọng nhưng không quyết định tất cả. Ba gói là quá ít để rút ra quy luật.
- 3 gói là quá ít để huấn luyện. Mã nguồn từ chối huấn luyện khi có dưới 30 gói đủ giá mọi nhà thầu. Mục tiêu là 300 gói.

**Cột dễ hiểu nhầm:**

| Cột | Ý nghĩa |
| --- | --- |
| `gia_goi_thau_vnd` | Giá bên mời thầu công bố trước |
| `gia_du_thau_vnd` | Giá nhà thầu bỏ ra, lấy từ biên bản mở thầu. Trống trong `bids.csv`, có 9 dòng trong bản `private/` |
| `gia_trung_vnd` | Giá trúng, lấy từ kết quả. Chỉ biết sau khi chấm, nên không được làm đầu vào dự báo |
| `so_nha_thau_tham_du` | Cũng chỉ biết sau khi mở thầu, không được làm đầu vào dự báo |

**File khác:** [company_leads.csv](market/company_leads.csv) có 3 doanh nghiệp chưa liên hệ. [templates/](market/templates/) có 3 mẫu trống để xin doanh nghiệp điền năng lực, định mức và lịch sử dự thầu.

`bids.csv` có mã số thuế của nhà thầu thật. Xem lại file này trước khi mở repo thành public.

## 3. `tenders/`: hồ sơ mời thầu

**[manifest.csv](tenders/manifest.csv)** theo dõi 32 mã gói vệ sinh. Đã tải 4 bản PDF xuất từ webform E-GP, có lớp chữ nên đọc được mà không cần OCR. Còn 28 mã chưa tải, và chưa có file đính kèm của gói nào. Có 8 dòng ghi tỉnh và giá gói.

**`tenders/raw/TNH-1658-2026/v1.pdf`** là bản scan 61 trang của gói vệ sinh cho hai bệnh viện TNH. Đây là HSMT của doanh nghiệp ngoài danh sách 32 mã E-GP.

**[labels/tnh-1658-2026.candidates.csv](tenders/labels/tnh-1658-2026.candidates.csv)** có 10 điều khoản ứng viên của hồ sơ đó.

| Trang | Điều khoản |
| --- | --- |
| 15 | Ít nhất 1 hợp đồng tương tự trong 2023–2025 |
| 42 | Phản hồi yêu cầu thường ≤ 30 phút, sự cố ≤ 15 phút; bù người ở vị trí trọng yếu trong ca hoặc trong 2 giờ |
| 43 | Thay nhân sự không phù hợp trong 24 giờ |
| 47 | Hợp đồng 12 tháng; bảo đảm thực hiện 2%; thanh toán trong 45 ngày làm việc |
| 60 | Diện tích hầm B1 4.749 m², tầng 1 1.923 m² |

Đợt C đã đối chiếu trang ảnh 42 và 47 để lập 7 nhãn nháp. Kết quả ở `artifacts/tender-review/TNH-1658-2026/labels.draft.jsonl` và đang chờ duyệt chéo. Bốn hồ sơ E-GP có thêm 12 nhãn nháp trong cùng thư mục, tổng cộng 19. Nhãn chưa duyệt chéo thì chưa được dùng để báo độ chính xác. Các dòng diện tích ở trang 60 phục vụ phân tích khối lượng.

**Chi tiết đáng dùng khi demo.** Trang 60 ghi tổng diện tích "~25.327 m²", nhưng cộng các tầng trong bảng được **25.827 m²**, lệch 500 m². Phần mô tả còn tính tầng 13 vào phạm vi, trong khi bảng không có tầng 13. Nhà thầu dùng con số tổng để tính nhân sự sẽ tính thiếu. Đây là nội dung thật để gửi đề nghị làm rõ. Cùng trang ghi hợp đồng cũ dùng 24 nhân viên, có thể đối chiếu với kết quả dự toán.

## 4. `external/legal/`: văn bản pháp lý

| Văn bản | Dùng cho |
| --- | --- |
| Luật Đấu thầu 22/2023 | Điều 44 khoản 3 về điều kiện hạn chế nhà thầu; Điều 16 về hành vi bị cấm |
| Nghị định 214/2025 | Quy trình lựa chọn nhà thầu, kiến nghị |
| Thông tư 79/2025 (5 phần) | Mẫu E-HSMT và bảng tiêu chí trên webform |
| Thông tư 168/2026 (bản scan) | Sửa đổi mẫu hồ sơ. Cần kiểm hiệu lực theo ngày phát hành từng gói |

## 5. `external/vibidlqa/`: hỏi đáp Luật Đấu thầu

Có 3.013 câu hỏi kèm đoạn luật và đáp án, chia 1.928 / 482 / 603. Dùng để chấm trợ lý hỏi đáp. Một phần dựa trên Nghị định 24/2024 đã bị thay thế, nên cần lọc trước khi dùng.

## 6. `external/paraguay-dncp/`: đấu giá công khai của Paraguay

Bộ này có giá của **từng** nhà thầu, đúng thứ dữ liệu Việt Nam đang thiếu. Nhóm dùng nó để thử mã của mô hình xác suất trúng. Kết quả chạy ngày 23/12 bằng [paraguay_win.py](../ai/eval/paraguay_win.py):

| Chỉ số trên 798 lượt kiểm tra | Mô hình | Đoán theo tỉ lệ trúng chung |
| --- | --- | --- |
| AUC (0,5 là đoán bừa, càng cao càng tốt) | 0,554 | 0,500 |
| Brier (càng thấp càng tốt) | 0,257 | 0,247 |

**Kết quả này yếu.** Mô hình xếp hạng chỉ nhỉnh hơn đoán bừa, và xác suất nó đưa ra còn kém hơn cách đoán đơn giản. Không dùng nó làm bằng chứng mô hình dự báo tốt.

Một nguyên nhân khả dĩ là Paraguay đấu giá ngược nhiều vòng: giá nộp đầu tiên còn bị hạ tiếp, nên ít quyết định ai thắng. Gói một túi hồ sơ ở Việt Nam chỉ nộp giá một lần. Muốn biết mô hình có tốt hơn ở Việt Nam không thì phải đo trên dữ liệu Việt Nam.

Trong 6.243 phiên có 2.508 phiên ghép được với giá gói. Phần còn lại bị loại vì không đủ căn cứ để ghép.

## 7. `external/bidcorpus-gold/`: hồ sơ thầu Brazil

Tiếng Bồ Đào Nha, có nhãn loại điều khoản. Mã nguồn hiện chưa dùng. Giữ để tham khảo cách gắn nhãn.

## Có dữ liệu rồi thì làm gì tiếp

Xếp theo mức tác động đến điểm thi.

| # | Việc | Ai | Kết quả nhận được |
| --- | --- | --- | --- |
| 1 | Chép giá mọi nhà thầu từ biên bản mở thầu vào `gia_du_thau_vnd`. Đã có 3 gói. Làm nốt 5 gói đang có trong `bids.csv`, rồi tăng lên ít nhất 30 gói | BA | Đủ điều kiện chạy thử mô hình xác suất trúng Việt Nam |
| 2 | Phỏng vấn 3 người làm thầu theo [interviews/guide.md](interviews/guide.md) | BA | Bằng chứng cho 10 điểm xác thực vấn đề |
| 3 | Duyệt chéo 19 nhãn nháp với PDF gốc, người duyệt khác người gắn | Cả nhóm | Bộ nhãn thật đầu tiên |
| 4 | Tải tiếp 28 mã còn lại, gắn nhãn ít nhất 10 hồ sơ | BA + AI | Đo được tỉ lệ sót điều khoản và độ đúng trang |
| 5 | Xin một doanh nghiệp điền 3 file trong `market/templates/` | BA | Ca demo thật thay cho giả lập |

Việc 1 cho giá trị cao nhất: không có nó, đường cong xác suất trúng trong demo phải ghi là giả định.

## Bốn quy tắc khi dùng

1. **Không trộn nguồn.** Số giả lập, Paraguay và Việt Nam báo riêng.
2. **Không dùng thông tin biết sau.** Giá trúng và số người tham dự không được làm đầu vào dự báo.
3. **Chia tập theo gói.** Mọi phiên bản và trang của một gói nằm chung một tập.
4. **Ghi nguồn từng dòng, không tự điền chỗ trống.** Thiếu thì để trống.
