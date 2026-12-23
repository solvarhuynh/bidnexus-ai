# Căn cứ dữ liệu và kế hoạch thu thập

Ngày truy cập: 23/12/2026. Từng dòng trong CSV có link cụ thể để xem lại. Các PDF đã thu và trường đang chờ truy cập được ghi trong [kế hoạch Đợt C](../docs/plan.md#đợt-c--tích-hợp-dịch-vụ-và-thu-dữ-liệu).

## 1. Nguồn ưu tiên

| Nguồn | Đường dẫn | Dùng để |
|---|---|---|
| Hệ thống mạng đấu thầu quốc gia (nguồn sơ cấp) | https://muasamcong.mof.gov.vn/ | TBMT, E-HSMT, webform, biên bản mở thầu, KQLCNT; tra bằng mã TBMT. |
| DauThau.info (nguồn thứ cấp) | https://dauthau.asia/ | Kiểm tra chéo thông báo, kết quả mở và kết quả lựa chọn. Các link chi tiết có ngay trong CSV. |
| Xuất Excel kết quả | https://dauthau.asia/exportresult/ | Nguồn có chức năng xuất dữ liệu nhưng yêu cầu tài khoản; xác minh trường đầu ra, chi phí, quyền nghiên cứu trước khi mua. |
| Hướng dẫn xuất | https://dauthau.asia/news/tin-tuc/xuat-du-lieu-ket-qua-trung-thau-ra-excel-bang-diem-tren-dauthau-info-1831.html | Kiểm tra bộ lọc và mẫu xuất. |
| API mở thầu của nhà cung cấp | https://dauthau.asia/news/tin-tuc/goi-api-cua-dauthau-info-cung-cap-them-ban-ghi-thong-tin-ket-qua-mo-thau-1057.html | Đề nghị cấp mẫu và quyền lấy dữ liệu kết quả mở thầu; chưa gọi API/chưa có quyền. |
| TT 79/2025/TT-BTC (04/08/2025) | https://vanban.chinhphu.vn/?classid=1&docid=214844&pageid=27160 | Căn cứ mẫu hồ sơ; Điều 26 khoản 3 liên quan các trường webform. |
| Công báo, Bảng số 01 | https://congbao.chinhphu.vn/tai-ve-van-ban-so-79-2025-tt-btc-45913-58404#page=64 | Minh họa mẫu tiêu chí năng lực và kinh nghiệm phi tư vấn; không phải hồ sơ thực tế của một gói. |
| TT 168/2026/TT-BTC | https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/11/168-btc.signed.pdf | Văn bản sửa đổi cần rà soát điều khoản, hiệu lực, chuyển tiếp theo ngày phát hành từng hồ sơ; không hardcode một mẫu cho cả 2025–2026. |
| PDF HSMT TNH | https://portal.tnh.com.vn/file/d3d628f3-5181-4859-a7c1-aa9fce61c758.pdf | Bản xem trước công khai: kinh nghiệm, diện tích, SLA, tài chính. Nguồn doanh nghiệp, ngoài mẫu 3 thành phố. |

## 2. Thu đủ 300 gói
Khoảng thời gian đề xuất: 23/12/2024–23/12/2026 (theo ngày mở thầu). Khu vực Hà Nội, TP.HCM, Đà Nẵng (địa điểm thực hiện, thống nhất cách xử lý sáp nhập theo thời điểm). Gói phi tư vấn, đã mở và có kết quả cuối, ưu tiên vệ sinh, sau đó bổ sung bảo vệ/chăm sóc cây xanh nếu quá ít. Lấy tất cả gói phù hợp trong phạm vi nếu khả thi; nếu chọn mẫu, ghi rõ tiêu chí và số gói bị loại, không chọn chỉ các gói có người thắng thuận tiện.

1. Trên E-GP tra cứu TBMT theo bộ lọc và từ khóa: vệ sinh, làm sạch, vệ sinh công nghiệp; lưu mã TBMT/phiên bản, ngày, tỉnh, giá gói.
2. Tải/tra cứu biên bản mở thầu và KQLCNT tương ứng. Nếu có quyền xuất từ nhà cung cấp, yêu cầu **tất cả nhà thầu**, không chỉ thắng, cùng giá dự thầu sau giảm giá, trạng thái đánh giá và khóa lô/liên danh. Kiểm tra 10 gói với E-GP trước khi mua hoặc thu hàng loạt.
3. Ghép bằng mã TBMT gốc + phiên bản kết quả phù hợp + lot_id + bidder_group_id, đối chiếu số người dự. Chỉ gắn true/false khi có kết quả rõ; phân biệt không được đánh giá, không hợp lệ và không trúng.
4. Lưu link mỗi dòng, ngày lấy, phiên bản, nguồn file gốc/lưu riêng checksum nếu tải được. Duyệt lại trường thiếu và ngoại lệ.
5. Ưu tiên subset làm sạch; mục tiêu 300 **gói duy nhất**, không đếm 300 lượt nhà thầu. Tách dữ liệu thu chính thức khỏi synthetic.

## 3. Thu 30–50 E-HSMT (ít nhất 5 scan)
Danh sách 32 TBMT là đầu mối, không phải số file đã thu. Mở E-GP theo mã và phiên bản; tải tài liệu từ nguồn được phép (khi cần, dùng Windows và công cụ Client Agent theo hướng dẫn cổng). Lưu PDF gốc theo raw/<ma_tbmt>/v<n>.pdf, phụ lục và webform có ngày truy xuất; giữ mã gốc và phiên bản trong manifest. Nếu chỉ được xem online, lưu link/vị trí và ghi trạng thái, không làm giả PDF.

Thu cả yêu cầu từ bảng dữ liệu, năng lực/kinh nghiệm và tính hợp lệ trên webform, cùng phụ lục kỹ thuật và SLA. Quy định webform phải xét đúng mẫu và thời điểm hồ sơ. Với evidence từ webform, ghi source_type=webform, chapter/table/row và URL; page_number chỉ có nghĩa nếu có bản xuất cố định. Không gán trang giả. Dùng PDF kiểm tra page_number 1-based theo file, đối chiếu số trang in nếu khác. Với scan, xác nhận lớp text và trang ảnh, không gọi PDF có chữ ký là scan nếu chưa kiểm tra.

Nhãn mỗi dòng: ma_tbmt, source_type, version, page_number (nullable cho webform), source_locator, evidence_text, requirement_type, operator, threshold, unit, mandatory (nullable), applicability, restrictive (true/false/null), reviewer, verified_at. Tách rule định tính/định lượng, điều kiện OR/AND và từng thành viên liên danh. Chỉ gắn gold khi người duyệt đã tra bằng chứng. Hai người gắn nhãn chéo 10 hồ sơ; split theo gói gốc, không tách các trang hoặc phiên bản cùng gói.

Mô hình đánh giá: retrieval Recall@k/page hit; trích điều khoản precision/recall/F1 và exact-match ngưỡng/đơn vị, tỷ lệ điều khoản bắt buộc bỏ sót; đo thời gian cùng tập hồ sơ với baseline thủ công. 10 ứng viên TNH là ví dụ khởi tạo, không đủ để đo chất lượng hay fine-tune.

## 4. Công ty và nghiên cứu người dùng
Ba đầu mối trong company_leads.csv có lịch sử tham gia gói mẫu; liên hệ qua website công khai, chưa có sự đồng ý hay hợp tác. Không dùng số nhân sự marketing làm công suất khả dụng thực tế. Dữ liệu ca/tuần, hợp đồng đang thực hiện, thiết bị, định mức, lịch sử nộp/trúng và chi phí chỉ lấy khi doanh nghiệp đồng ý; khóa mã ẩn danh, tách bản gốc khỏi Git; quyền truy cập giới hạn. Tuyệt đối không trao đổi giá dự kiến giữa nhà thầu cạnh tranh.

Phỏng vấn theo guide.md. Ghi số đã phỏng vấn và số có bằng chứng, không tạo câu trả lời giả.

## 5. Khi vấn đáp
- “Mẫu ban đầu có 8 gói thực tế, 23 lượt độc lập, 8 thắng và 15 thua; đối chiếu ba loại trang công khai, có mã và URL theo dòng. Chúng tôi chưa sở hữu 300 gói.”
- “Chúng tôi đã đối chiếu giá mở thầu của 3 gói trên E-GP. Giá trúng trong KQLCNT là dữ liệu hậu kiểm.”
- “Hồ sơ TNH công khai giúp thử đọc điều khoản trang 15, 42–43, 47, 60. Đây là HSMT doanh nghiệp để thử pipeline, không thay thế 30 E-HSMT đã gắn nhãn. Phần webform cần thu riêng theo mẫu hồ sơ áp dụng.”
- “Dữ liệu vận hành của doanh nghiệp cần xin phép; nếu demo dùng giả định, chúng tôi ghi rõ synthetic và không công bố như kết quả đo.”
- “Số liệu 2025 về toàn bộ hệ thống không đại diện trực tiếp ngành vệ sinh. TAM/SAM/SOM cần xác minh từ dữ liệu ngành và phỏng vấn, chưa chốt số.”
