# data/tenders · HSMT và nhãn điều khoản

Mục tiêu là đo được câu "AI đọc đúng điều khoản và đúng trang", thay vì chỉ khẳng định.

## Thu gì

- 30–50 E-HSMT dịch vụ phi tư vấn công khai trên Hệ thống mạng đấu thầu quốc gia (muasamcong.mof.gov.vn). Ưu tiên vệ sinh tòa nhà, bệnh viện, trường học, sau đó đến bảo vệ và chăm sóc cây xanh.
- Ít nhất 5 bản scan, để thử SmartReader.
- Từ năm 2025, phần lớn tiêu chí năng lực và kinh nghiệm nằm ở webform E-HSMT theo Thông tư 79/2025/TT-BTC, không còn nằm trong PDF. Khi thu, chụp hoặc chép cả bảng webform và ghi rõ nguồn là `webform`.

## Cấu trúc cục bộ

```text
tenders/
├── raw/<ma_tbmt>/v<n>.pdf          # bản gốc, không sửa
├── labels/<ma_tbmt>.jsonl          # mỗi dòng một điều khoản
└── manifest.csv                    # ma_tbmt, link, ngày tải, tỉnh, lĩnh vực, giá gói, người gắn nhãn, split
```

Bản tải từ nút webform E-GP là PDF. Khi chỉ có bản xuất này, `pdf_path` và `webform_path` cùng chỉ vào PDF. Tệp `v<n>.source.json` cạnh PDF ghi URL, phiên bản, checksum và trạng thái quyền sử dụng. Nhãn đang chờ duyệt chéo lưu cục bộ ở `artifacts/tender-review/<ma_tbmt>/labels.draft.jsonl`.

Mỗi dòng nhãn có các trường tương ứng `VerifiedRequirement` trong `contracts/`: `page_number`, `evidence_text` (chép nguyên văn), `requirement_type`, `operator`, `threshold`, `unit`, `mandatory`, `applicability`. Có thêm `restrictive` (true/false/null) cho bộ phát hiện điều khoản hạn chế cạnh tranh.

## Quy tắc

- Chia train/dev/test theo **mã TBMT**. Các phiên bản sửa đổi của cùng gói nằm chung một split.
- Hai người gắn nhãn chéo ít nhất 10 hồ sơ để đo độ đồng thuận.
- Chỉ dùng tài liệu đã công khai. Không đưa thông tin cá nhân (CCCD, số điện thoại cán bộ) vào nhãn.
