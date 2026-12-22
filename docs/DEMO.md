# Kịch bản chấp nhận

[Fixture JSON](../data/synthetic/demo-cases.json) lưu đầu vào và kết quả kỳ vọng riêng cho từng ca. API chạy thuật toán từ đầu vào. Các test đối chiếu với kết quả kỳ vọng.

| Case | Thao tác | Kết quả chấp nhận |
| --- | --- | --- |
| 01 — Danh mục | Tối ưu A/B/C với 12 người rồi tăng chi phí B thêm 70 triệu VND. | Ban đầu B+C, lãi 205 triệu, dùng 10 người. Stress chọn A+C, lãi 160 triệu, dùng 12 người. A+B cần 14 người. |
| 02 — Liên danh | Gói D cần 15 người và một hợp đồng tương tự. Đánh giá XY/XZ/YZ, sau đó cho Y rút. | XY và XZ PASS. YZ FAIL vì thiếu hợp đồng tương tự. Đánh giá lại XZ theo toàn bộ ràng buộc. Trả infeasible nếu mọi thay thế bị loại. |
| 03 — Shapley | Tính cho ba ứng viên, rồi tính lại trên liên danh XY. | X/Y/Z lần lượt 60/15/15 triệu VND. Với XY, X/Y là 45/45 triệu VND, không có phân bổ cho Z. |
| 04 — Không khả thi | Ép chọn A+B dưới giới hạn 12 người. | INFEASIBLE và lý do staff cần 14, có 12. Giữ nguyên ràng buộc. |

1. Chạy ứng dụng theo [README](../README.md). Vào **Hồ sơ thầu**, mở PDF mẫu gói D và tra cứu `nhân sự`. Chỉ cho người xem số trang, đoạn dẫn và trạng thái gợi ý chưa xác minh. Hai điều kiện đã duyệt thủ công cho demo xuất hiện trong luồng liên danh.
2. Vào **Điều hành kịch bản**, xem danh mục cơ sở và đổi chi phí gói B thêm `70` triệu đồng. Bấm **Tính lại kịch bản** và so sánh hai cột. Giải thích rằng lợi nhuận là doanh thu trừ chi phí theo giả định trúng và thực hiện các gói đã chọn.
3. Bấm **Đặt lại**, ép chọn A và B rồi tính lại. Chỉ ra giới hạn 12 người và trạng thái `INFEASIBLE`.
4. Đặt lại, cho Y rút và tính lại. Mở **Liên danh** để xem X+Z, đối chiếu nguyên nhân Y+Z không đạt ở ca cơ sở và xem Fair Share theo thành viên được chọn.
5. Mở **Hồ sơ và báo cáo** để xem kịch bản và bản xem trước trong phiên hiện tại. Các mốc lưu bền, duyệt và xuất file được theo dõi tại [ROADMAP.md](ROADMAP.md).
