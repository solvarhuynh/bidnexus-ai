# Bảo mật và tuân thủ

Prototype phục vụ phát triển local. Compose bind cổng backend/frontend vào loopback, giữ PostgreSQL trong mạng nội bộ và đọc secret từ môi trường. Readiness chỉ phản hồi trạng thái tổng quát, kiểm DB bằng câu lệnh `SELECT 1` cố định. Yêu cầu POST từ trình duyệt bị giới hạn origin, còn mọi response demo đặt `Cache-Control: no-store`. UI hiển thị văn bản PDF qua React và bản Nginx có Content Security Policy.

PDF được đọc trong bộ nhớ theo request. Parser chạy ở tiến trình con, có giới hạn kích thước, số trang, lượng văn bản, thời gian, số lượt đồng thời và bộ nhớ trên Linux. Ứng dụng bỏ qua tên tệp khi xử lý. Tài liệu chỉ đi qua bộ đọc và tra cứu từ khóa, các gợi ý giữ trạng thái `UNVERIFIED`. Tính lại kịch bản dùng fixture và không đẩy dữ liệu đi dịch vụ ngoài. Rule engine loại ứng viên thiếu consent phù hợp và backend giữ ràng buộc dù có force-select.

Phạm vi review local gồm biên upload, request kịch bản, nguồn dữ liệu, ràng buộc consent và lockfiles. Tiến trình parser vẫn chạy cùng user hệ thống. Trước môi trường chia sẻ cần hoàn thiện các kiểm soát dưới đây.

| Ranh giới | Kiểm soát dự kiến và ca kiểm |
| --- | --- |
| API và tenant | Xác thực JWT qua thư viện chuẩn, kiểm issuer/audience/thời hạn. Áp dụng RBAC và tenant trên query, file và job. Test truy cập chéo tenant và thao tác sai quyền. |
| Đồng ý chia sẻ | Tối thiểu hóa trường và thời hạn, ghi phạm vi và thu hồi. Test consent hết hạn và partner withdrawal. |
| PDF/scan | Giới hạn kích thước, kiểm loại tệp bằng nội dung, parser cách ly và lưu private. Nội dung tài liệu là dữ liệu. Trích xuất JSON theo schema, đối chiếu nguồn và chặn tác động công cụ từ chỉ dẫn trong PDF. |
| Phê duyệt | Kiểm version và quyền, audit append-only với actor và thời gian. Undo ghi bản mới. Chỉ xuất sau duyệt và kiểm quyền tải. |
| Vận hành | TLS khi chia sẻ, secret store và quyền tối thiểu, log ẩn dữ liệu riêng, retention/backup theo chính sách. Rà quyền sử dụng HSMT, API, thư viện và model. |

Giữ quy tắc theo HSMT, tư cách và pháp luật được chuyên gia xác minh. Cấm dùng hoặc trao đổi giá bí mật của đối thủ, gợi ý thông thầu hoặc phân chia thị trường và chia sẻ ngoài consent. Ép chọn luôn chịu ràng buộc cứng. Việc nộp hồ sơ và cam kết/thay đổi liên danh chính thức thuộc người có thẩm quyền.
