# Dữ liệu

Mới xem lần đầu: đọc [giải thích từng bộ dữ liệu](GIAI_THICH_DATA.md) trước.

[Bộ fixture demo](synthetic/demo-cases.json) giữ các ca hồi quy A/B/C và X/Y/Z cho API demo và test thuật toán. Các mã A–D và X–Z là nhãn ổn định của fixture.

Workspace dùng PDF do người dùng tải hoặc mẫu `SYNTHETIC` tạo qua API. Mỗi gói có UUID. Kho phiên local lưu PDF gốc, checksum, bằng chứng và điều khoản theo phiên bản. API quyết định đọc bản ghi của đúng gói đã tải. Test có thể tải PDF mẫu dưới dạng multipart để kiểm điểm vào thật.

[Bộ dữ liệu sinh tự động](synthetic/generated-demo.json) gồm 20 doanh nghiệp, 8 gói thầu và 5 kịch bản stress. Seed mặc định `20261222`, phiên bản `1`. Dữ liệu gồm lịch nhân sự và thiết bị, hợp đồng hiện hữu, chứng chỉ, trạng thái đồng ý, điều kiện dự thầu, khối lượng và tiền VND. Các điều kiện sinh từ mã nguồn chưa có trang HSMT và có trạng thái `UNVERIFIED`.

Từ root của repository, chạy `python data/generate_synthetic.py` để tái tạo file hoặc truyền `--seed` và `--output` để sinh bộ riêng.

`raw/`, `interim/`, `processed/`, `annotations/` và `manifests/` là các vùng dữ liệu cục bộ được tạo khi cần. Chỉ đưa fixture nhỏ được phép chia sẻ vào Git. Xem [kế hoạch dữ liệu](../docs/development.md#dữ-liệu-và-quyền-sử-dụng).

## Bố cục

```text
data/
├── synthetic/        # fixture hồi quy A/B/C, X/Y/Z và bộ sinh theo seed (Git)
├── market/           # 8 gói thật, 23 lượt dự thầu, đầu mối doanh nghiệp, templates/ (Git)
├── tenders/          # manifest 32 TBMT, nhãn ứng viên trong labels/ (Git); raw/ PDF gốc (ngoài Git)
├── interviews/       # bộ câu hỏi + tracker (Git); notes/ biên bản (ngoài Git)
├── external/         # pháp lý, QA, benchmark quốc tế (ngoài Git, tải bằng script)
├── GIAI_THICH_DATA.md # mỗi bộ là gì, dùng vào đâu, đủ chưa
├── SOURCES.md        # căn cứ nguồn và quy trình thu đủ 300 gói / 30 E-HSMT
└── fetch_external.py # tải lại mọi nguồn ngoài + ghi external/MANIFEST.json (SHA-256)
```

Từ gốc repo: `python data/fetch_external.py --large` (khoảng 285 MB).

## Hiện có và còn thiếu (23/12/2026)

| Nhóm | Đã có | Mục tiêu | Ghi chú |
| --- | --- | --- | --- |
| Kết quả thầu VN ([market/](market/README.md)) | 8 gói, 23 lượt (8 trúng / 15 trượt), HN · HCM · ĐN | 300 gói | Đã đối chiếu giá mở thầu của 3 gói (9 lượt, 6 trượt) với E-GP và lưu cục bộ trong `market/private/` |
| E-HSMT ([tenders/](tenders/README.md)) | 4 PDF xuất webform trên 32 mã TBMT và 1 HSMT TNH scan 61 trang | 30 hồ sơ có nhãn | 19 nhãn nháp, chưa duyệt chéo |
| Doanh nghiệp | 3 đầu mối chưa liên hệ, 3 template | 2–3 doanh nghiệp đồng ý | |
| Phỏng vấn ([interviews/](interviews/guide.md)) | Bộ câu hỏi, tracker rỗng | 5–8 cuộc | |
| Pháp lý ([external/legal](fetch_external.py)) | Luật 22/2023, NĐ 214/2025, TT 79/2025 (5 phần), TT 168/2026 (**scan**) | Đủ | Căn cứ rule và bộ phát hiện điều khoản hạn chế |
| QA pháp lý | ViBidLQA v1 (3.013 cặp, context/question/answer) | Đủ cho eval | Dựa trên NĐ 24/2024 đã bị thay |
| Benchmark phương pháp | BidCorpus gold (BR), Paraguay DNCP 2025 có giá từng nhà thầu | Đủ để kiểm mã | Không trộn với số liệu VN. P(win) trên Paraguay còn yếu: AUC 0,554, Brier 0,257 so với 0,247 của baseline |

Không tải: WB Procurement Notices (chỉ thông báo), Ấn Độ 3,45 GB, TED, ADB, ViLegalText, VieOCR/VieDocOCR (gated, SmartReader thay vai trò OCR), corpus luật 214–785 MB (chỉ cần khi làm RAG rộng; có thể thêm sau).

Quy tắc: chia split theo mã TBMT gốc; không dùng giá trúng hay số người tham dự làm feature dự báo trước khi nộp; ghi nguồn từng dòng; ẩn danh dữ liệu doanh nghiệp theo Nghị định 13/2023. Repo đang private; xem lại `market/bids.csv` (có MST nhà thầu) trước khi public.
