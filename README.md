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

FastAPI chạy modular monolith. Compose dùng PostgreSQL để lưu nghiệp vụ. Chạy local với uv có thể dùng SQLite. Xem phạm vi và bằng chứng tại [progress.md](docs/progress.md), hướng phát triển dự thi tại [competition.md](docs/competition.md).

## Bố cục repository · 3 người, 3 workspace

```text
contracts/      # Dùng chung · schema Pydantic (bidnexus_contracts). Đổi cần cả 3 người duyệt.
ai/             # Thành viên 1 · AI: đọc HSMT, trích điều khoản, mô hình xác suất trúng, đánh giá
├── src/bidnexus_ai/
├── tests/
└── eval/       # manifest thực nghiệm, script đo recall/citation/AUC
decision/       # Thành viên 2 · Decision: eligibility, năng lực, dự toán, CP-SAT, liên danh, Shapley
├── src/bidnexus_decision/
└── tests/
product/        # Thành viên 3 · Product: mọi thứ người dùng chạm vào
├── api/        # FastAPI (bidnexus_api), lưu trữ, duyệt, xuất DOCX
├── web/        # React + Vite + Nginx
├── mobile/     # Expo Go
└── deploy/     # Modal, smoke test
data/           # Fixture synthetic + vùng thu dữ liệu thật (tenders/, market/)
docs/           # Kiến trúc, phát triển, tiến độ, chiến lược dự thi, tài nguyên hình
pyproject.toml  # uv workspace chung, một uv.lock cho mọi package Python
```

| Theo tiêu chí chấm | Workspace chính |
| --- | --- |
| Phương pháp AI (V1 25đ) · Năng lực và hiệu quả AI (V2 25đ) | `ai/`, phần mô hình trong `decision/` |
| Đổi mới sáng tạo · Thiết kế và kiến trúc | `decision/` + `docs/` |
| Mức độ hoàn thiện MVP (V2 30đ) · Triển khai và mở rộng (V2 20đ) | `product/` |
| Giá trị, thị trường, mô hình kinh doanh (V1 15đ, V2 25đ) | Kinh tế/BA, `data/market/`, `docs/` |

FastAPI gọi bộ đọc PDF từ `bidnexus_ai` và các thuật toán từ `bidnexus_decision`. Cả ba dùng schema từ `bidnexus_contracts`.

## Chạy local

Với Docker Compose v2:

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
# Điền POSTGRES_PASSWORD riêng trong .env.
docker compose up --build --wait
```

Mở **http://127.0.0.1:8080/#workspace**. Thêm hồ sơ mẫu, mở trang nguồn, xác minh điều khoản, nhập lịch và định mức, tính danh mục, tạo phiên bản thay đổi, duyệt và xuất. [Kịch bản từng bước](docs/progress.md#demo-xuyên-suốt-trên-web-local)

API docs ở **http://127.0.0.1:8000/docs**. Chạy phát triển với Python 3.11, uv và Node.js 22 LTS / 24 LTS, mọi lệnh Python chạy từ gốc repo:

```powershell
uv sync --locked --all-packages
uv run --locked --all-packages pytest          # hoặc: make check-ai | check-decision | check-api
uv run --locked --package bidnexus-api --env-file .env python -m uvicorn bidnexus_api.main:app --reload
```

[development.md](docs/development.md#chạy-local)

## App Expo Go

Cài Expo Go tương thích SDK 58 trên điện thoại. Kết nối cùng Wi-Fi với máy phát triển rồi chạy từ gốc repo.

```powershell
Set-Location product/mobile
npm ci
npm start
```

Quét QR trong Expo Go trên Android hoặc bằng Camera trên iOS. App gọi API demo trên Modal để tính lại danh mục, kiểm tra liên danh và đọc PDF. [Hướng dẫn Expo Go](docs/development.md#expo-go).

## Triển khai Modal

Từ root repo, sau khi đăng nhập tài khoản Modal:

```powershell
python -m pip install -r product/deploy/tools.txt
modal setup
$env:MODAL_SERVER_URL = 'https://api.modal.com'
modal deploy product/deploy/modal_app.py
```

CLI trả URL web. Chạy lại lệnh deploy để cập nhật sau khi kiểm tra local. Web chạy CPU; fine-tuning và checkpoint trên Volume sẽ được cấu hình riêng khi có dataset. Xem [runbook Modal](docs/development.md#triển-khai-modal).

## Nhóm và tài liệu

| Thành viên | Workspace | Bàn giao chính |
| --- | --- | --- |
| 1 · AI | [ai/](ai/README.md) | Đọc HSMT (SmartReader/LLM), trích điều khoản có trang nguồn, mô hình xác suất trúng, bộ đánh giá |
| 2 · Decision | [decision/](decision/README.md) | Tối ưu danh mục có xác suất trúng, năng lực theo tuần, dự toán, liên danh dự phòng |
| 3 · Product | [product/](product/README.md) | API, web, mobile, deploy, bảo mật, demo end-to-end |
| Kinh tế/BA | ngoài repo · [data/market/](data/market/README.md) | Phỏng vấn, định mức, TAM-SAM-SOM, mô hình kinh doanh, proposal song ngữ |

- [competition.md](docs/competition.md): thể lệ, đối thủ, hướng đề tài mới, kế hoạch dữ liệu và lịch nộp.
- [architecture.md](docs/architecture.md): các luồng, API, data contracts và quyết định kiến trúc.
- [development.md](docs/development.md): chạy, deploy, dữ liệu, đánh giá và bảo mật.
- [progress.md](docs/progress.md): trạng thái thực tế, nghiệm thu và kế hoạch tích hợp.
- [AGENTS.md](AGENTS.md): quy trình làm việc và quyền sở hữu.

Mã nguồn theo [LICENSE](LICENSE); HSMT, API và model weights có điều kiện sử dụng riêng.
