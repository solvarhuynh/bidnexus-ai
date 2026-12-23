# decision/ · Thành viên 2

Workspace này trả lời câu hỏi **"Tuần này nên nộp những gói nào, giá bao nhiêu, để khi trúng vẫn làm nổi và có lãi?"**. Đây là phần khác biệt cốt lõi so với thị trường.

| Module | Nội dung |
| --- | --- |
| [operations.py](src/bidnexus_decision/operations.py) | Trừ hợp đồng hiện có khỏi năng lực theo tuần. Dựng phương án độc lập và liên danh, mô phỏng nhu cầu, dự toán, tính giá sàn. Gọi CP-SAT |
| [portfolio.py](src/bidnexus_decision/portfolio.py) | Mô hình CP-SAT: mỗi gói chọn tối đa một phương án, ràng buộc tài nguyên theo `công_ty:tuần:tài_nguyên`, ngân sách, ép chọn |
| [consortium.py](src/bidnexus_decision/consortium.py) | Điều kiện cộng gộp, theo thành viên, theo phần việc; consent; đối tác rút |
| [fair_share.py](src/bidnexus_decision/fair_share.py) | Shapley bằng VND nguyên |
| [simulation.py](src/bidnexus_decision/simulation.py) | Dải P10/P50/P90 chi phí có seed |

[OPTIMIZATION.md](OPTIMIZATION.md) mô tả công thức và giả định.

## Việc cần làm cho vòng thi

1. **Tối ưu có xác suất trúng (bid overbooking).**
   - Mô hình hiện tại giả định trúng mọi gói được chọn. Bản mới nhận `P(win)` từ `ai/` và sinh N kịch bản trúng hoặc trượt (Monte Carlo có seed).
   - Bài toán chọn tập hồ sơ cần nộp và mức giá cho mỗi gói, nhằm tối đa lợi nhuận kỳ vọng.
   - Ràng buộc: số kịch bản vượt năng lực không quá α. Đây là chance constraint giải bằng sample average approximation trên CP-SAT, mỗi kịch bản có biến "phải xử lý phần vượt".
2. **Phương án dự phòng.** Trong kịch bản vượt năng lực, phần vượt được giao cho liên danh hoặc thầu phụ đã có consent, với chi phí cao hơn. Phần này dùng lại `consortium.py`.
3. **Chọn mức giá.** Mỗi gói có 3–5 mức giá rời rạc, mỗi mức có một `P(win)` riêng. Mỗi gói chọn tối đa một cặp (phương án, mức giá). Phần này tận dụng ràng buộc `conflict_group` sẵn có.
4. **Giải thích.** Trả ra phân phối lợi nhuận, xác suất vỡ năng lực theo tuần và lý do loại từng gói.

Các ca hồi quy A/B/C và X/Y/Z phải tiếp tục đạt khi `P(win)=1`.

```powershell
uv run --locked --all-packages pytest decision/tests -q   # từ gốc repo, hoặc: make check-decision
```
