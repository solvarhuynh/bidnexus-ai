# Decision Engine

**Phụ trách** Vai trò Optimization/AI. Việc tiếp nhận theo tên sẽ được cập nhật khi nhóm sẵn sàng.

Phạm vi theo mục 11.1 của proposal gồm rule engine, ghép liên danh, Fair Share, CP-SAT, chọn danh mục, mô phỏng, stress test và test ca thuật toán. Đầu vào gồm điều khoản đã xác minh, năng lực theo kỳ, quyền chia sẻ và snapshot kịch bản. Đầu ra gồm trạng thái đủ điều kiện và giải thích, tổ hợp liên danh, đóng góp Fair Share, danh mục có trạng thái solver và kết quả mô phỏng.

Thuật toán chạy trong [package `bidnexus.decision`](../platform/backend/src/bidnexus/decision/) của modular monolith. [Thiết kế tối ưu và mô phỏng](OPTIMIZATION.md) mô tả cách tính, các giả định và giới hạn của prototype. Các ca A/B/C và X/Y/Z lấy đầu vào từ [fixture dùng chung](../../data/synthetic/demo-cases.json). Xem [tiêu chí demo](../../docs/PROGRESS.md#kịch-bản-chấp-nhận) để tái hiện trên giao diện.

Chạy kiểm thử thuật toán từ `backend/platform/backend`.

```powershell
uv run --locked python -m pytest tests/unit/test_decision_portfolio.py tests/unit/test_decision_consortium.py tests/unit/test_decision_fair_and_simulation.py
```

Phối hợp với [Intelligence · AI/ML](../intelligence/README.md) về điều khoản và bằng chứng, với [Platform](../platform/README.md) về API và kết quả hiển thị, và với Kinh tế/BA về hàm giá trị, chi phí và giả định. Xem [lộ trình](../../docs/PROGRESS.md#lộ-trình) và [data contracts](../../docs/ARCHITECTURE.md#data-contracts).
