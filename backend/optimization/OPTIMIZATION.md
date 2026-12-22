# Tối ưu và mô phỏng

Prototype chạy thuật toán sau bằng dữ liệu giả lập có kiểm thử. Hồ sơ thật cần xác nhận điều khoản, năng lực, consent và các giả định kinh tế trước khi dùng kết quả.

## Danh mục CP-SAT

Mỗi gói có biến nhị phân chọn hay bỏ. Chỉ gói có kết quả `PASS` mới có thể được chọn. Ở mỗi mốc bắt đầu gói, bộ giải kiểm tổng nhân sự và thiết bị của các gói đang chồng lịch. Khoảng thời gian nửa mở cho phép gói bắt đầu đúng lúc gói khác kết thúc. CP-SAT dùng hạn mức nhân sự và thiết bị còn lại đã tính bên ngoài danh mục, cố định trong khung thời gian demo. Ngân sách giới hạn tổng chi phí của danh mục. Loại gói, ép chọn, xung đột tư cách và biên tối thiểu là ràng buộc cứng. Mục tiêu là tổng doanh thu trừ chi phí với giả định các gói đã chọn trúng và thực hiện theo dự toán.

Giá sàn nội bộ với chi phí nguyên VND `C` và biên `m` tính trên doanh thu là `ceil(C / (1 - m))`. Dùng basis points và phép chia nguyên làm tròn lên. Nếu ép A+B với 12 người, kết quả `INFEASIBLE` kèm chẩn đoán cần 14 người. `OPTIMAL` có chứng minh tối ưu, `FEASIBLE` có nghiệm, `INFEASIBLE` có chứng minh vô nghiệm và `UNKNOWN` giữ nguyên khi bộ giải chưa kết luận. Giới hạn một lượt giải là một giây. Unit test đối chiếu hàm mục tiêu với duyệt cạn trên 10 bộ nhỏ có seed.

## Liên danh và Shapley

Duyệt tổ hợp có doanh nghiệp chủ trì trong tối đa 20 doanh nghiệp và tối đa bốn thành viên mỗi tổ hợp. Đối tác cần consent đang hiệu lực, đúng nơi nhận, mục đích và trường dữ liệu. Loại đối tác rút hoặc có xung đột tư cách. Mỗi điều kiện chỉ cộng gộp ở phạm vi đã quy định. Nhà thầu có thể được gán một phần việc trong prototype. Nguồn lực được kiểm ở các mốc lịch liên quan và trừ cam kết đang hoạt động của từng công ty. Số giờ công chỉ được đối chiếu khi khoảng đo khớp toàn bộ kỳ đánh giá. Điều kiện hoặc bằng chứng thiếu, sai đơn vị hay chưa xác minh được giữ ở `UNKNOWN` nếu số đã biết chưa đủ để kết luận.

Sắp tổ hợp đạt theo số thành viên và thứ tự định danh để kết quả đồng hạng ổn định. Với hàm giá trị `v` đã định nghĩa, Shapley tính trung bình đóng góp biên `v(S ∪ {i}) - v(S)` bằng phân số chính xác. Khi quy đổi sang VND nguyên, phân bổ phần dư theo phần lẻ lớn nhất và phá hòa theo mã thành viên. Tổng phân chia bằng `v(N) - v(∅)`. Tính lại trên đúng nhóm được chọn khi thành viên thay đổi. Kết quả phục vụ đàm phán.

## Mô phỏng

Mô hình công suất cố định lấy công suất bằng số nhân viên nhân năng suất theo giờ và áp trần thiết bị nếu công việc cần thiết bị. Đối chiếu công suất trong thời hạn SLA với khối lượng để tính số đơn vị công việc thiếu. Chi phí danh nghĩa gồm chi phí cơ sở, chi phí theo khối lượng và khoản phạt thiếu hụt. Có thể lấy nhiều mẫu bằng biến thiên basis points phân phối đều rời rạc quanh chi phí danh nghĩa với seed và số lượt mẫu rõ ràng. Giả định công suất đều theo giờ và phân phối chi phí dùng cho stress test giả lập.
