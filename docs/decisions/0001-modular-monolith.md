# ADR 0001 · Modular monolith và probe cùng origin

**Trạng thái** Đã chấp nhận cho M0.

Một developer cần hiểu đường đi từ trình duyệt đến database và kiểm thử từng thuật toán độc lập. Chọn FastAPI modular monolith, PostgreSQL, React/Vite và một reverse proxy cùng origin. Backend giữ domain theo năng lực nghiệp vụ, với adapter tích hợp đặt tại ranh giới hạ tầng. Dùng integer VND, snapshot kịch bản và bằng chứng gắn phiên bản.

Cách này giữ startup, deployment và debug đơn giản, đồng thời yêu cầu kỷ luật về ranh giới module. Tách worker hoặc service khi có số đo về tải OCR, độ trễ hoặc nhu cầu cách ly. Quản lý dependency bằng uv và npm lockfile. Tạo migration đầu tiên khi milestone có thực thể cần lưu.
