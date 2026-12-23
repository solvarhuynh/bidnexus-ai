# BidNexus AI — Bộ dữ liệu khởi đầu (23/12/2026)

**Trạng thái:** dữ liệu mẫu thực tế từ các trang công khai; không phải bộ dữ liệu 300 gói đã hoàn chỉnh, không được gọi là dữ liệu huấn luyện đạt chuẩn.

| Mục tiêu | Đã có | Còn thiếu |
|---|---:|---|
| 300 gói, 24 tháng, 2–3 tỉnh/thành | 8 gói; 23 lượt dự thầu (8 trúng, 15 không trúng), 3 thành phố | 292 gói; giá mở thầu, trạng thái hợp lệ |
| 30 E-HSMT và 5 scan | 32 đầu mối TBMT; 1 PDF HSMT khác có link công khai; 10 ứng viên điều khoản có trang | tải file gốc, webform, xác nhận scan, gắn nhãn và review |
| 2–3 hồ sơ doanh nghiệp | 3 doanh nghiệp có lịch sử công khai; mẫu thu dữ liệu | năng lực nội bộ, định mức và lịch sử được phép |
| 5–8 phỏng vấn | bộ câu hỏi và mẫu theo dõi | chưa phỏng vấn |

## Dùng ngay
- `market/packages.csv`: một dòng/gói; tổng hợp ngân sách và giá trúng, không cộng trùng giá từ bids.csv.
- `market/bids.csv`: một dòng/nhà thầu độc lập/gói, theo schema README repo và các cột nguồn. Mở CSV với UTF-8, nhập MST dưới dạng chuỗi để giữ số 0 đầu.
- `tenders/manifest.csv`: danh sách tìm hồ sơ. Đây là THÔNG BÁO mời thầu, không phải PDF đã tải. Chỉ 8 gói đã ghép bộ 3 nguồn đầy đủ trong bảng market; các đầu mối khác cần kiểm tra phiên bản, địa điểm, kết quả và quyền truy cập.
- `tenders/public_pdf_leads.csv`: một HSMT công khai của doanh nghiệp, không mặc định đồng nhất E-HSMT theo TT79.
- `tenders/tnh_candidate_requirements.csv`: 10 ứng viên trích từ bản xem trước PDF công khai, dùng để phát triển pipeline; không phải nhãn gold, không chứa trích nguyên văn. Tải PDF gốc và kiểm tra trang, ngữ cảnh, điều kiện OR/AND, phạm vi trước khi nhập bộ rule.
- `market/company_*_template.csv` và `interviews/`: biểu mẫu rỗng để thu dữ liệu có sự đồng ý, không có số giả.

## Chất lượng và xử lý
- Nguồn 8 gói là trang dữ liệu thứ cấp DauThau.info hiển thị lại các trường mở thầu/kết quả; chưa lưu biên bản gốc ký số từ E-GP.
- Ngày mở thầu trong mẫu: 23/01/2025–03/08/2026. Tỉnh/thành lấy theo nơi thực hiện gói, không phải địa chỉ nhà thầu.
- Không ghi nhận giá dự thầu lúc mở thầu vì nguồn yêu cầu đăng nhập; giá nhà thầu thắng hiển thị tại KQLCNT nằm trong cột riêng. `hop_le` để trống vì không thể suy ra từ việc thắng/thua. Các trường chưa xác minh để trống; không điền 0.
- `ben_moi_thau` chỉ điền khi đúng trường; `chu_dau_tu` lưu riêng. `linh_vuc` là phân loại phi tư vấn, `nganh` là vệ sinh.
- Loại các trường hợp có nhiều lô hoặc liên danh khỏi bộ 8 gói đơn giản; thông báo có các trường hợp này vẫn ở danh sách lead để xử lý sau. Khi mở rộng, thêm khóa lot_id và bidder_group_id, không coi từng thành viên là một lượt dự thầu độc lập.
- Không dùng giá trúng, kết quả, số người tham dự biết được sau đóng thầu, hoặc thông tin rút từ biên bản mở thầu làm feature nếu mô hình dự báo tại thời điểm trước nộp thầu. Chỉ dùng dữ liệu thực sự biết ở thời điểm dự báo. Chia theo thời gian và nhóm mã TBMT gốc; mọi phiên bản chung split.
- Không báo cáo F1, tỷ lệ thắng dự báo, TAM/SAM/SOM hoặc độ chính xác kết luận từ mẫu chọn thuận tiện này.
- Về quyền sử dụng: ưu tiên E-GP và dữ liệu được cấp quyền; đọc điều khoản nguồn trước thu hàng loạt, không vượt đăng nhập, không coi nguồn có thể xem công khai là giấy phép huấn luyện hoặc tái phân phối. Không đưa hồ sơ, dữ liệu vận hành bí mật hoặc giá đang đấu thầu của các đối thủ vào repo công khai.

Chi tiết nguồn và kế hoạch thu đủ: xem SOURCES.md.
