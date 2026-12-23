# Decision Engine

**Phụ trách** Vai trò Optimization. Người khởi tạo đang tích hợp cả nền tảng trong giai đoạn đầu.

Workspace đánh giá điều khoản đã xác minh, trừ các cam kết khỏi năng lực theo tuần và mô phỏng trước khi tối ưu danh mục bằng CP-SAT. Đầu ra gồm tư cách, lý do, lịch tài nguyên, dự toán và danh mục chọn từ phương án độc lập hoặc liên danh đã khai. Tìm tổ hợp X/Y/Z và tính Fair Share được kiểm trong luồng demo synthetic.

Thuật toán chạy trong [package `bidnexus_decision`](src/bidnexus_decision/) của modular monolith. [Thiết kế tối ưu và mô phỏng](OPTIMIZATION.md) mô tả cách tính, các giả định và giới hạn của prototype. Các ca A/B/C và X/Y/Z lấy đầu vào từ [fixture dùng chung](../../data/synthetic/demo-cases.json). Xem [tiêu chí demo](../../docs/PROGRESS.md#kịch-bản-chấp-nhận) để tái hiện trên giao diện.

Chạy kiểm thử thuật toán từ `backend`.

```powershell
uv run --locked --all-packages pytest decision-engine/tests
```

Phối hợp với [AI/ML](../ai/README.md) về điều khoản và bằng chứng, với [Full-stack](../full-stack/README.md) về API và kết quả hiển thị, và với Kinh tế/BA về hàm giá trị, chi phí và giả định. Xem [kế hoạch tích hợp](../../docs/PROGRESS.md#kế-hoạch-tích-hợp-hiện-tại) và [data contract](../../docs/ARCHITECTURE.md#data-contract-và-nguyên-tắc).
