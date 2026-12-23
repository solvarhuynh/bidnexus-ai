<div align="center">
  <img src="docs/assets/banner.gif" alt="BidNexus AI — VNPT AI Hackathon 2026" width="82%" />
  <p>
    <img src="https://img.shields.io/badge/VNPT_AI_Hackathon-2026-236547?style=flat-square" alt="VNPT AI Hackathon 2026" />
    <img src="https://img.shields.io/badge/Track_1-The_Dreamer-456b5a?style=flat-square" alt="Track 1 — The Dreamer" />
    <img src="https://img.shields.io/badge/Data-Synthetic-d6a24a?style=flat-square" alt="Synthetic demo data" />
  </p>
</div>

BidNexus AI giúp nhà thầu dịch vụ vệ sinh **sàng lọc nhiều hồ sơ, kiểm lịch còn trống và chọn danh mục có thể thực hiện với biên lợi nhuận mục tiêu**. Khi một gói thiếu năng lực có thể bù đắp, hệ thống kiểm phương án liên danh theo điều kiện và phần việc.

Luồng web local đi từ PDF có trang nguồn đến **xác minh điều khoản, dự toán theo tuần, tối ưu, duyệt và xuất DOCX**. Đề 06 Bidding · Track 1 The Dreamer · VNPT AI Hackathon 2026.

**[Mở bản demo dữ liệu mẫu trên Modal](https://trungnghia1862--bidnexus-ai-web.us-east.modal.run)**

<p align="center">
  <img src="docs/assets/pipeline.svg" alt="Pipeline bằng chứng PDF và quyết định kinh tế của BidNexus AI" width="100%" />
</p>

## Không gian đấu thầu

![Không gian đấu thầu trên Compose, so sánh dự toán và giá sàn giữa hai phiên bản synthetic](docs/assets/workspace.png)

[Tổng quan demo Modal](docs/assets/overview.png) · [Kịch bản demo Modal](docs/assets/scenario.png)

## Các ca hồi quy synthetic

| Thao tác | Kết quả tính từ thuật toán |
| --- | --- |
| A/B/C, giới hạn 12 người | Chọn **B+C**, lãi **205 triệu VND**, dùng 10 người. |
| Tăng chi phí B thêm 70 triệu VND | Chọn **A+C**, lãi **160 triệu VND**, dùng 12 người. |
| Ép chọn A+B | **INFEASIBLE**: cần 14 người, có 12. |
| Gói D cần 15 người và hợp đồng tương tự | XY và XZ đạt; YZ thiếu hợp đồng tương tự. Y rút thì kiểm tra lại XZ. |
| Fair Share trên X/Y/Z, rồi trên XY | Shapley lần lượt **60/15/15** và **45/45 triệu VND**. |

Lợi nhuận là doanh thu trừ chi phí theo giả định trúng và thực hiện các gói đã chọn. Các số trên là ca kiểm thử synthetic, chưa phải kết quả vận hành hay đánh giá mô hình trên dữ liệu thật.

## Kiến trúc

1. **Hồ sơ.** Nạp PDF vào từng gói, lưu phiên bản và checksum. Xem điều khoản, xác minh từ trang nguồn và xác nhận đã rà đủ. Scan cần OCR được giữ ở trạng thái chờ.
2. **Vận hành và kinh tế.** Trừ hợp đồng hiện hữu khỏi năng lực theo tuần, đối chiếu điều kiện, mô phỏng khối lượng và dự toán từng phương án. Tính giá sàn từ chi phí và biên tối thiểu.
3. **Danh mục và bàn giao.** CP-SAT chọn cùng lúc các phương án độc lập và liên danh được phép, tối đa một phương án mỗi gói. Live Control giữ phiên bản và so sánh với bản cơ sở. Duyệt đúng phiên bản rồi tải DOCX.

FastAPI chạy modular monolith. Compose dùng PostgreSQL để lưu nghiệp vụ. Chạy local với uv có thể dùng SQLite. Xem phạm vi và bằng chứng tại [PROGRESS.md](docs/PROGRESS.md).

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

Mở **http://127.0.0.1:8080/#workspace**. Thêm hồ sơ mẫu, mở trang nguồn, xác minh điều khoản, nhập lịch và định mức, tính danh mục, tạo phiên bản thay đổi, duyệt và xuất. [Kịch bản từng bước](docs/PROGRESS.md#demo-xuyên-suốt-trên-web-local)

API docs ở **http://127.0.0.1:8000/docs**. Có thể chạy phát triển với Python 3.11, uv và Node.js 22 LTS / 24 LTS theo [DEVELOPMENT.md](docs/DEVELOPMENT.md#chạy-local).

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
- [PROGRESS.md](docs/PROGRESS.md): trạng thái thực tế, nghiệm thu, phạm vi và kế hoạch tích hợp hiện tại.
- [AGENTS.md](AGENTS.md): quy trình làm việc và quyền sở hữu.

Mã nguồn theo [LICENSE](LICENSE); HSMT, API và model weights có điều kiện sử dụng riêng.
