# Kế hoạch dữ liệu

Prototype có fixture nghiệm thu A/B/C và X/Y/Z, một PDF mẫu và bộ sinh theo seed cho 20 doanh nghiệp, 8 gói thầu và 5 ca stress. Xem cách tái tạo tại [data/README.md](../data/README.md). Chưa thu HSMT hay dữ liệu doanh nghiệp thật trong repo. Mục tiêu M1 gồm 5–10 HSMT có quyền sử dụng, tập nhãn điều khoản, cặp query–evidence và kiểm tra dữ liệu synthetic theo giả định nghiệp vụ.

1. Tra cứu EGP qua chức năng được phép. Đối chiếu mã thông báo và phiên bản mới nhất. Ghi nhận nguồn và quyền tái sử dụng trước khi tải, chia sẻ hoặc gửi nhà cung cấp OCR. Thông báo công khai được ghi đúng loại nguồn.
2. Lưu bản gốc private với manifest có source_type, source_url (nếu có), collected_at, document_version, checksum, usage_permission, synthetic, verification_status. Lưu seed và phiên bản generator cho dữ liệu giả lập. Ghi lại tình trạng quyền và loại bỏ bản trùng theo ID, phiên bản và checksum.
3. Chuẩn hóa Unicode, bảo toàn số trang/bảng, lưu lineage đến file gốc. Che hoặc loại dữ liệu cá nhân trước khi đưa vào bộ làm việc được chia sẻ. Kiểm trang trắng, lỗi OCR, ngôn ngữ và nguồn thiếu.
4. Gắn nhãn nhân sự, kinh nghiệm, chứng chỉ, thiết bị, tài chính, thời hạn, loại khác, bắt buộc và phạm vi áp dụng. Gắn evidence đúng trang. Hai người soát điều khoản khó khi có reviewer. Ghi bất đồng và trạng thái chưa xác minh.
5. Chia train/validation/test theo document ID và giữ các phiên bản cùng tender trong một split để chống leakage. Với 10 hồ sơ có thể dùng 6/2/2. Với tập nhỏ hơn, ghi giới hạn và dùng đánh giá thăm dò theo hồ sơ. Giữ dữ liệu synthetic ngoài báo cáo chất lượng trên HSMT thật.

HSMT, hồ sơ năng lực thật, model và vector index lưu ngoài Git. Tách nguồn riêng tư khỏi fixture được cấp phép. Dùng [fixture demo](../data/synthetic/demo-cases.json) cho test kỹ thuật.
