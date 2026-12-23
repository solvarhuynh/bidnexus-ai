<div align="center">
  <img src="docs/assets/banner.gif" alt="BidNexus AI — VNPT AI Hackathon 2026" width="82%" />
  <p>
    <img src="https://img.shields.io/badge/VNPT_AI_Hackathon-2026-236547?style=flat-square" alt="VNPT AI Hackathon 2026" />
    <img src="https://img.shields.io/badge/Track_1-The_Dreamer-456b5a?style=flat-square" alt="Track 1 — The Dreamer" />
    <img src="https://img.shields.io/badge/Data-Synthetic-d6a24a?style=flat-square" alt="Synthetic demo data" />
  </p>
</div>

BidNexus AI hỗ trợ nhà thầu SME quyết định **dự gói nào, liên danh với ai và có đủ nguồn lực để thực hiện có lãi hay không**. Phạm vi đầu tiên là vệ sinh công nghiệp và vận hành cơ sở, thuộc Đề 06 Bidding của VNPT AI Hackathon 2026.

Prototype kết nối PDF có dẫn chứng với không gian thử kịch bản kinh tế. Luồng tính quyết định hiện dùng fixture synthetic đã xác minh; điều khoản trích từ PDF mới cần người dùng xác minh trước khi tích hợp vào rule engine.

**[Mở bản demo trên Modal](https://trungnghia1862--bidnexus-ai-web.us-east.modal.run)**

<p align="center">
  <img src="docs/assets/pipeline.svg" alt="Pipeline bằng chứng PDF và quyết định kinh tế của BidNexus AI" width="100%" />
</p>

## Giao diện

| Tổng quan | Điều hành kịch bản |
| --- | --- |
| ![Tổng quan danh mục và nguồn lực](docs/assets/overview.png) | ![So sánh danh mục cơ sở và kịch bản](docs/assets/scenario.png) |

## Các ca demo

| Thao tác | Kết quả tính từ thuật toán |
| --- | --- |
| A/B/C, giới hạn 12 người | Chọn **B+C**, lãi **205 triệu VND**, dùng 10 người. |
| Tăng chi phí B thêm 70 triệu VND | Chọn **A+C**, lãi **160 triệu VND**, dùng 12 người. |
| Ép chọn A+B | **INFEASIBLE**: cần 14 người, có 12. |
| Gói D cần 15 người và hợp đồng tương tự | XY và XZ đạt; YZ thiếu hợp đồng tương tự. Y rút thì kiểm tra lại XZ. |
| Fair Share trên X/Y/Z, rồi trên XY | Shapley lần lượt **60/15/15** và **45/45 triệu VND**. |

Lợi nhuận là doanh thu trừ chi phí theo giả định trúng và thực hiện các gói đã chọn. Các số trên là ca kiểm thử synthetic, chưa phải kết quả vận hành hay đánh giá mô hình trên dữ liệu thật.

## Kiến trúc

1. **Document Intelligence:** kiểm PDF, hash, tách trang và đoạn; tra cứu từ khóa với trích dẫn trang. Gợi ý giữ trạng thái `UNVERIFIED`; bản scan được đánh dấu cần OCR.
2. **Eligibility & Consortium:** đối chiếu bằng chứng, phạm vi điều kiện, consent và lịch; giữ `PASS`, `FAIL`, `UNKNOWN`. Tìm tổ hợp có doanh nghiệp chủ trì.
3. **Economic Decision:** OR-Tools CP-SAT chọn danh mục dưới ràng buộc cứng; Shapley tính Fair Share trên đúng nhóm thành viên; mô phỏng chi phí và công suất theo seed.
4. **Workspace:** React gọi FastAPI thật, so sánh trước/sau, hiển thị lý do, lịch sử trong phiên và bản xem báo cáo. Thay giả định kinh tế không chạy lại bước xử lý tài liệu.

FastAPI chạy modular monolith; PostgreSQL hiện phục vụ readiness, chưa lưu nghiệp vụ. PhoBERT, Hybrid RAG, SmartReader/SmartBot, xác thực, phê duyệt và xuất DOCX/XLSX chờ dataset hoặc milestone tiếp theo. Xem [trạng thái và bằng chứng](docs/PROGRESS.md).

## Bố cục repository

```text
backend/                # Python workspace và lockfile dùng chung
├── ai/                 # AI/ML · src/, tests/, cấu hình thực nghiệm
├── decision-engine/    # Optimization · src/, tests/, giả định
├── full-stack/         # Full-stack · src/ FastAPI, tests/ tích hợp
└── common/             # Hợp đồng Pydantic dùng chung
frontend/
├── web/                # React, Vite, Nginx
└── app/                # Expo Go, Android và iOS
data/                   # Fixture và generator synthetic
deploy/                # Modal web deployment
docs/                  # 3 tài liệu chính và tài nguyên hình ảnh
```

Mỗi vai trò có workspace chứa mã và test của mình trong `backend/`. FastAPI gọi bộ đọc PDF từ `bidnexus_ai` và các thuật toán từ `bidnexus_decision`. Cả ba dùng schema từ `bidnexus_common`. [Cách các workspace liên kết](backend/README.md)

## Chạy local

Với Docker Compose v2:

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
# Điền POSTGRES_PASSWORD riêng trong .env.
docker compose up --build --wait
```

Mở **http://127.0.0.1:8080**. API docs ở **http://127.0.0.1:8000/docs**. Dùng PDF mẫu và mở **Điều hành kịch bản** để thử các ca phía trên. Chỉ dùng tài liệu thử nghiệm phi nhạy cảm trong bản demo.

Phát triển trực tiếp với Python 3.11 + uv và Node.js 22 LTS / 24 LTS; lệnh kiểm tra và cấu hình tại [DEVELOPMENT.md](docs/DEVELOPMENT.md#chạy-local).

## App Expo Go

Cài Expo Go tương thích SDK 58 trên điện thoại. Kết nối cùng Wi-Fi với máy phát triển rồi chạy từ gốc repo.

```powershell
Set-Location frontend/app
npm ci
npm start
```

Quét QR trong Expo Go trên Android hoặc bằng Camera trên iOS. App gọi API demo trên Modal để tính lại danh mục, kiểm tra liên danh và đọc PDF. [Hướng dẫn Expo Go](docs/DEVELOPMENT.md#expo-go).

## Triển khai Modal

Từ root repo, sau khi đăng nhập tài khoản Modal:

```powershell
python -m pip install -r deploy/tools.txt
modal setup
$env:MODAL_SERVER_URL = 'https://api.modal.com'
modal deploy deploy/modal_app.py
```

CLI trả URL web. Chạy lại lệnh deploy để cập nhật sau khi kiểm tra local. Web chạy CPU; fine-tuning và checkpoint trên Volume sẽ được cấu hình riêng khi có dataset. Xem [runbook Modal](docs/DEVELOPMENT.md#triển-khai-modal).

## Nhóm và tài liệu

| Vai trò | Module |
| --- | --- |
| Người khởi tạo · AI/ML, tích hợp nền tảng giai đoạn đầu | [AI/ML](backend/ai/README.md) |
| Optimization | [Decision Engine](backend/decision-engine/README.md) |
| Full-stack | [Backend](backend/full-stack/README.md), [Frontend](frontend/web/), [Mobile](frontend/app/) |
| Kinh tế/BA · xác nhận nghiệp vụ và giả định | Phối hợp ngoài repo |

- [ARCHITECTURE.md](docs/ARCHITECTURE.md): các luồng, API, data contracts và quyết định kiến trúc.
- [DEVELOPMENT.md](docs/DEVELOPMENT.md): chạy, deploy, dữ liệu, đánh giá và bảo mật.
- [PROGRESS.md](docs/PROGRESS.md): trạng thái thực tế, nghiệm thu, phạm vi và lộ trình.
- [AGENTS.md](AGENTS.md): quy trình làm việc và quyền sở hữu.

Mã nguồn theo [LICENSE](LICENSE); HSMT, API và model weights có điều kiện sử dụng riêng.
