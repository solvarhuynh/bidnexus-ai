# Dữ liệu

[Bộ fixture demo](synthetic/demo-cases.json) giữ các ca hồi quy A/B/C và X/Y/Z cho API demo và test thuật toán. Các mã A–D và X–Z là nhãn ổn định của fixture.

Workspace dùng PDF do người dùng tải hoặc mẫu `SYNTHETIC` tạo qua API. Mỗi gói có UUID. Kho phiên local lưu PDF gốc, checksum, bằng chứng và điều khoản theo phiên bản. API quyết định đọc bản ghi của đúng gói đã tải. Test có thể tải PDF mẫu dưới dạng multipart để kiểm điểm vào thật.

[Bộ dữ liệu sinh tự động](synthetic/generated-demo.json) gồm 20 doanh nghiệp, 8 gói thầu và 5 kịch bản stress. Seed mặc định `20261222`, phiên bản `1`. Dữ liệu gồm lịch nhân sự và thiết bị, hợp đồng hiện hữu, chứng chỉ, trạng thái đồng ý, điều kiện dự thầu, khối lượng và tiền VND. Các điều kiện sinh từ mã nguồn chưa có trang HSMT và có trạng thái `UNVERIFIED`.

Từ root của repository, chạy `python data/generate_synthetic.py` để tái tạo file hoặc truyền `--seed` và `--output` để sinh bộ riêng.

`raw/`, `interim/`, `processed/`, `annotations/` và `manifests/` là các vùng dữ liệu cục bộ được tạo khi cần. Chỉ đưa fixture nhỏ được phép chia sẻ vào Git. Xem [kế hoạch dữ liệu](../docs/DEVELOPMENT.md#dữ-liệu-và-quyền-sử-dụng).
