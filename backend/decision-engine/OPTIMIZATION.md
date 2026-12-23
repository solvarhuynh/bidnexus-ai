# Tối ưu và mô phỏng

[Operations](src/bidnexus_decision/operations.py) nhận điều khoản đã xác minh và kế hoạch của từng gói, lịch của từng công ty, cam kết hiện hữu, định mức, consent và phần việc. API lấy điều khoản từ đúng phiên bản hồ sơ đã nạp. Fixture A/B/C và X/Y/Z vẫn phục vụ API hồi quy.

## Từ năng lực tới phương án

1. Trừ cam kết khỏi tổng người và thiết bị theo từng công ty, tuần và tài nguyên. Ghi phần vượt phân bổ và hợp đồng gây xung đột nếu phiên được phép thấy mã hợp đồng.
2. Tạo phương án độc lập và các phương án liên danh đã khai. Kiểm consent, xung đột và đối tác đã rút. Phân chia nguyên khối lượng và doanh thu theo basis points của từng thành viên.
3. Dàn khối lượng theo tuần. Từ số giờ SLA và năng suất, lấy trần số người và thiết bị cần để hoàn thành, áp mức tối thiểu từ điều khoản đã xác minh. Tính công suất bị giới hạn bởi tài nguyên chậm hơn, thời gian thực hiện và phần việc thiếu theo năng lực còn lại.
4. Đánh giá điều khoản và tính khả thi. Điều khoản bắt buộc chưa xác minh, chưa được hỗ trợ, hoặc chưa đủ chứng cứ giữ `UNKNOWN`. Kiểm điều kiện theo phạm vi cộng gộp hoặc từng thành viên và phần việc. Trả tuần thiếu, số lượng, nguyên nhân và cảnh báo.
5. Tính dự toán và giá sàn danh nghĩa của phương án. CP-SAT nhận nhu cầu theo tuần cùng chi phí, doanh thu và tư cách.

## Dự toán theo định mức

```text
giờ công tuần = max(ceil(khối lượng / năng suất người), người cần × giờ thực hiện)
giờ máy tuần = số máy cần × số giờ SLA
chi phí cơ sở = giờ công × đơn giá + giờ máy × đơn giá + vật tư theo khối lượng
              + vận chuyển theo tuần có phân bổ + chi phí cố định
dự phòng = ceil(chi phí cơ sở × contingency_bps / 10.000)
tổng chi phí = chi phí cơ sở + dự phòng + điều chỉnh
giá sàn = ceil(tổng chi phí / (1 − biên lợi nhuận tối thiểu))
```

Kiểu số đồng nguyên và biên theo basis points. Thiết bị thay đổi theo bậc của nhu cầu. Số giờ công phụ thuộc cả người và giới hạn năng suất thiết bị. Điều chỉnh chi phí áp cho nhà thầu chủ trì. Mẫu kỹ thuật workload 240 → 300 có nhu cầu 6 → 8 người, 2 → 3 thiết bị, chi phí 315 → 396,5 triệu đồng và giá sàn 350 → 440.555.556 đồng ở biên 10%.

Mô phỏng rủi ro lấy biến động basis points phân phối đều rời rạc quanh chi phí danh nghĩa, có seed và số mẫu. P10/P50/P90 dùng để xem độ nhạy; hàm mục tiêu dùng chi phí danh nghĩa. Cần hiệu chỉnh định mức và phân phối trên dữ liệu được cấp quyền khi có pilot.

## Danh mục CP-SAT

Mỗi phương án là một biến nhị phân. Chọn tối đa một phương án mỗi gói, cân đối toàn danh mục theo từng công ty, tuần và tài nguyên, giữ ngân sách và biên tối thiểu. Lợi nhuận đưa vào mục tiêu là phần doanh thu của nhà thầu chủ trì trừ chi phí của chính công ty đó. Rút đối tác vô hiệu hóa các phương án liên quan rồi tính lại toàn danh mục. Ép chọn bổ sung yêu cầu chọn gói và vẫn giữ mọi ràng buộc khác.

`OPTIMAL` có chứng minh tối ưu, `FEASIBLE` có nghiệm hợp lệ, `INFEASIBLE` có chứng minh vô nghiệm và `UNKNOWN` là bộ giải chưa kết luận. Các kết quả danh mục, lý do chọn hoặc loại, lịch và dự toán được lưu cùng kịch bản.

## Shapley và phạm vi

Shapley ở luồng demo lấy trung bình đóng góp biên theo hàm giá trị của các tổ hợp. Khi quy đổi sang VND nguyên, chia phần dư theo phần lẻ lớn nhất rồi theo mã thành viên. Tổng phần chia bằng `v(N) − v(∅)`. Dùng kết quả để thảo luận đóng góp.

Năng lực hiện tính tổng theo từng công ty và tuần. Vai trò chuyên môn, lịch từng cá nhân, biểu giá làm thêm/thay ca và tự tìm đối tác là hạng mục sau.

Chạy `uv run --locked --all-packages pytest decision-engine/tests -q` từ `backend/`. Xem [bằng chứng nghiệm thu](../../docs/PROGRESS.md#kịch-bản-chấp-nhận).
