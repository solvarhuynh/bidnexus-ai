# data/market · Dữ liệu thị trường và cạnh tranh

Dữ liệu này nuôi mô hình xác suất trúng (`ai/`), mô phỏng danh mục (`decision/`) và số liệu thị trường cho proposal (BA).

## 1. Kết quả đấu thầu (quan trọng nhất)

Nguồn là biên bản mở thầu và KQLCNT công khai trên muasamcong. Biên bản mở thầu qua mạng liệt kê mọi nhà thầu tham dự và giá dự thầu của từng người.

`bids.csv`, mỗi dòng là một nhà thầu trong một gói:

| Cột | Ví dụ |
| --- | --- |
| `ma_tbmt`, `ngay_mo_thau`, `tinh`, `ben_moi_thau`, `linh_vuc` | IB2600xxxxxx, 2026-03-12, Đà Nẵng, BV ..., vệ sinh |
| `gia_goi_thau_vnd`, `hinh_thuc` (rộng rãi / chào hàng cạnh tranh / chỉ định), `phuong_thuc` (1 giai đoạn 1 túi / 2 túi) | |
| `ma_so_thue_nha_thau`, `gia_du_thau_vnd`, `gia_sau_giam_vnd` | |
| `hop_le` (true/false), `trung` (true/false), `gia_trung_vnd` | |
| `so_nha_thau_tham_du` | |

**Mục tiêu:** 300–1.000 gói dịch vụ phi tư vấn trong 24 tháng gần nhất, từ 2–3 tỉnh.

**Quy tắc thu:**
- Thu thủ công, hoặc qua nguồn có giấy phép như dữ liệu mở của nhà nước hay nhà cung cấp dữ liệu.
- Đọc điều khoản sử dụng của cổng trước khi dùng script, vì đã có thông báo cấm quét tự động.
- Giữ link nguồn cho từng dòng.

## 2. Hồ sơ doanh nghiệp mẫu (2–3 công ty thật hoặc ẩn danh)

| Nhóm dữ liệu | Nội dung |
| --- | --- |
| Năng lực | Nhân sự theo tuần hoặc ca, thiết bị, hợp đồng đang chạy (thời gian, số người chiếm) |
| Định mức | m²/giờ công theo loại mặt sàn, vật tư/m², lương theo vùng, chi phí thay ca và làm thêm |
| Lịch sử dự thầu | Gói đã nộp, trúng hay trượt, giá đã nộp, lý do bỏ gói |

Ẩn danh theo Nghị định 13/2023/NĐ-CP trước khi đưa vào repo. Bản gốc không vào Git.

## 3. Phỏng vấn và số liệu thị trường (BA)

- **Phỏng vấn:** 5–8 cuộc với người làm thầu hoặc vận hành. Ghi `interviews/<id>.md` với các câu hỏi sau:
  - Mỗi tháng bao nhiêu gói phù hợp, nộp bao nhiêu, trúng bao nhiêu.
  - Mất bao lâu đọc một HSMT.
  - Đã bao giờ trúng quá sức hoặc phải bỏ thầu chưa.
  - Sẵn sàng trả bao nhiêu.
- **Thị trường:**
  - Số nhà thầu đăng ký trên hệ thống: 220.360 (2025).
  - Số gói qua mạng 2025: 106.113, giá trị khoảng 1,2 triệu tỷ đồng.
  - Số nhà thầu bình quân mỗi gói: 2,78 (2025).
  - Số doanh nghiệp vệ sinh và dịch vụ tòa nhà, lấy theo mã ngành VSIC 8121/8129.
  - Ghi nguồn và ngày cho mọi con số.
