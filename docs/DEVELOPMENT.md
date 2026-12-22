# Phát triển và vận hành

Tài liệu này là nơi tra cứu cách chạy, triển khai, dữ liệu, đánh giá và bảo mật. [README](../README.md) là điểm bắt đầu; [kiến trúc](ARCHITECTURE.md) ghi hợp đồng; [tiến độ](PROGRESS.md) ghi bằng chứng và lộ trình.

## Chạy local

Cần Docker Compose v2, hoặc Python 3.11 + uv và Node.js 22.13+ dòng 22 LTS / 24 LTS.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
# Điền POSTGRES_PASSWORD riêng trước khi chạy.
docker compose up --build --wait
```

Mở `http://127.0.0.1:8080`; backend `/docs` ở cổng 8000. `/health` kiểm tiến trình, `/ready` kiểm PostgreSQL bằng `SELECT 1`. PostgreSQL chưa lưu nghiệp vụ. Dừng bằng `docker compose down`; giữ mật khẩu phù hợp volume đã có.

Repo dùng một `.env` ở thư mục gốc cho cấu hình local và `.env.example` làm mẫu cho Git. `GEMINI_API_KEY` là khóa dùng chung; `GEMINI_OCR_API_KEY` và `GEMINI_LIVE_CONTROL_API_KEY` dành cho hai luồng cần khóa riêng. Cả ba biến có thể để trống. Compose chỉ truyền chúng vào backend. Các luồng demo hiện tại chưa gọi Gemini.

Chạy phát triển với hai terminal:

```powershell
Set-Location backend/platform/backend
uv python install 3.11
uv sync --locked
uv run --locked --env-file ../../../.env python -m uvicorn bidnexus.main:app --reload
```

```powershell
Set-Location backend/platform/frontend
npm ci
npm run dev
```

Vite mặc định gọi backend `127.0.0.1:8000`; cấu hình `BIDNEXUS_BACKEND_URL` nếu đổi địa chỉ. Khi dùng PostgreSQL ngoài Compose, điền địa chỉ và thông tin kết nối tương ứng vào `.env`. Sau khi đổi thư mục, nếu launcher `.venv` giữ đường dẫn cũ, tạo lại môi trường bằng `uv venv --clear` rồi `uv sync --locked`.

## Expo Go

Từ `backend/platform/mobile`, chạy `npm ci` rồi `npm start` để mở Metro. Dùng Expo Go tương thích SDK 58 trên điện thoại cùng Wi-Fi và quét QR của Metro. Giữ terminal chạy trong lúc dùng app. Sau khi thay đổi mạng, quét lại QR mới. Nếu máy đang chạy một phiên Metro cho app này, có thể dùng luôn địa chỉ `exp://` của phiên đó.

Ứng dụng native gọi API HTTPS của Modal trong `api.ts`. Tổng quan dùng danh mục vừa tính. Kịch bản cho phép thay nhân sự, tăng chi phí B theo bước 10 triệu đồng và ép chọn gói. Liên danh tính lại khi Y hoặc Z rút. Hồ sơ đọc PDF mẫu hoặc gửi PDF thử nghiệm tối đa 5 MiB lên server. Các lựa chọn chỉ giữ trong phiên. Expo Go chạy qua Metro trên máy phát triển.

```powershell
npm run typecheck
npx expo-doctor
npx expo export --platform android
npx expo export --platform ios
```

## Kiểm tra

```powershell
Push-Location backend/platform/backend
uv run --locked ruff check .
uv run --locked python -m pytest
Pop-Location
Push-Location backend/platform/frontend
npm run lint
npm run typecheck
npm run build
Pop-Location
```

Kiểm qua giao diện các ca trong [tiến độ](PROGRESS.md#kịch-bản-chấp-nhận). Giữ kết quả test và benchmark đúng môi trường, commit, dữ liệu và seed đã chạy.

## Triển khai Modal

Từ root repo, đăng nhập đúng tài khoản Modal rồi triển khai ứng dụng CPU:

```powershell
python -m pip install -r deploy/tools.txt
modal setup
modal profile current
$env:MODAL_SERVER_URL = 'https://api.modal.com'
modal deploy deploy/modal_app.py
python deploy/smoke.py https://trungnghia1862--bidnexus-ai-web.us-east.modal.run
```

Web hiện tại: **https://trungnghia1862--bidnexus-ai-web.us-east.modal.run**, workspace `trungnghia1862`, app `bidnexus-ai`. Đã triển khai bằng Modal CLI 1.7.0. Biến `MODAL_SERVER_URL` chọn endpoint API đơn vì endpoint mặc định của CLI này bị timeout trên máy hiện tại.

Sau mỗi thay đổi, chạy kiểm tra local, deploy lại và chạy smoke bằng URL CLI trả về. Deploy web và push Git là hai thao tác riêng. Image dựng frontend bằng Node 22, cài backend từ nguồn và dùng dependency Python khóa từ uv. Khi đổi dependency backend, tái tạo danh sách deploy từ thư mục `backend/platform/backend`:

```powershell
uv export --locked --no-dev --no-emit-project --no-hashes --format requirements-txt --output-file ../../../deploy/requirements.txt
```

Web dùng CPU 1 core, RAM 1 GiB, tối đa 2 container và tự thu về 0 khi không hoạt động; không có GPU hay Volume. Cold start có thể cần chờ. Khi đổi tài khoản hoặc URL, đặt `$env:BIDNEXUS_PUBLIC_ORIGIN` bằng HTTPS origin chính xác trước khi deploy, rồi chạy smoke trên URL mới. Origin gồm hậu tố vùng như `.us-east.modal.run`; không dùng URL đoán. Muốn thử `modal serve`, lấy URL preview rồi đặt origin preview tương ứng và khởi động lại; bản deploy hiện tại mặc định chỉ nhận browser POST từ URL production.

Bản web là demo synthetic, không có tài khoản người dùng hoặc lưu trạng thái nghiệp vụ bền vững. Chỉ sử dụng PDF thử nghiệm phi nhạy cảm theo khả năng upload được cấu hình. Không đặt Modal token vào repo hoặc frontend. Readiness PostgreSQL có thể chưa cấu hình trong chế độ demo; `/health` và API synthetic vẫn là phép kiểm chức năng.

Fine-tuning là tác vụ riêng ở mốc sau: xác nhận dataset/split, model license, GPU và ngân sách; dùng Volume riêng cho checkpoint, manifest và cấu hình resume. Lệnh deploy web hiện tại không huấn luyện mô hình.

## Dữ liệu và quyền sử dụng


Prototype có fixture nghiệm thu A/B/C và X/Y/Z, một PDF mẫu và bộ sinh theo seed cho 20 doanh nghiệp, 8 gói thầu và 5 ca stress. Xem cách tái tạo tại [data/README.md](../data/README.md). Chưa thu HSMT hay dữ liệu doanh nghiệp thật trong repo. Mục tiêu M1 gồm 5–10 HSMT có quyền sử dụng, tập nhãn điều khoản, cặp query–evidence và kiểm tra dữ liệu synthetic theo giả định nghiệp vụ.

1. Tra cứu EGP qua chức năng được phép. Đối chiếu mã thông báo và phiên bản mới nhất. Ghi nhận nguồn và quyền tái sử dụng trước khi tải, chia sẻ hoặc gửi nhà cung cấp OCR. Thông báo công khai được ghi đúng loại nguồn.
2. Lưu bản gốc private với manifest có source_type, source_url (nếu có), collected_at, document_version, checksum, usage_permission, synthetic, verification_status. Lưu seed và phiên bản generator cho dữ liệu giả lập. Ghi lại tình trạng quyền và loại bỏ bản trùng theo ID, phiên bản và checksum.
3. Chuẩn hóa Unicode, bảo toàn số trang/bảng, lưu lineage đến file gốc. Che hoặc loại dữ liệu cá nhân trước khi đưa vào bộ làm việc được chia sẻ. Kiểm trang trắng, lỗi OCR, ngôn ngữ và nguồn thiếu.
4. Gắn nhãn nhân sự, kinh nghiệm, chứng chỉ, thiết bị, tài chính, thời hạn, loại khác, bắt buộc và phạm vi áp dụng. Gắn evidence đúng trang. Hai người soát điều khoản khó khi có reviewer. Ghi bất đồng và trạng thái chưa xác minh.
5. Chia train/validation/test theo document ID và giữ các phiên bản cùng tender trong một split để chống leakage. Với 10 hồ sơ có thể dùng 6/2/2. Với tập nhỏ hơn, ghi giới hạn và dùng đánh giá thăm dò theo hồ sơ. Giữ dữ liệu synthetic ngoài báo cáo chất lượng trên HSMT thật.

HSMT, hồ sơ năng lực thật, model và vector index lưu ngoài Git. Tách nguồn riêng tư khỏi fixture được cấp phép. Dùng [fixture demo](../data/synthetic/demo-cases.json) cho test kỹ thuật.


## Đánh giá


M0 chưa có dataset gắn nhãn hay kết quả benchmark. Định nghĩa run manifest gồm run ID, commit, môi trường, seed, dataset/split manifest, model/checkpoint, cấu hình, thời gian và đường dẫn kết quả. Đo các biến thể trên cùng tập test giữ riêng theo hồ sơ. Lưu kết quả thô để truy lại lỗi theo trang. Chỉ báo chỉ số đã chạy và phân biệt tập thật với synthetic.

| Nhiệm vụ | Biến thể | Metrics |
| --- | --- | --- |
| OCR | PDF parser và VNPT SmartReader trên scan/bảng | CER, WER, tỷ lệ trang đọc được |
| Phân loại | Keyword/regex, PhoBERT frozen + classifier head, fine-tuned PhoBERT | Precision, recall, F1, macro-F1, confusion matrix, mandatory-clause recall |
| Retrieval | BM25, BGE-M3, hybrid, hybrid + bge-reranker-v2-m3 | Recall@K, MRR, nDCG@K, p50/p95 latency |
| LLM extraction | Structured extraction với schema và bằng chứng, đánh giá lỗi phủ định và trang | Field-level F1, exact match, citation accuracy, schema validation rate, hallucination error rate |
| Tối ưu | Greedy, brute force quy mô nhỏ, CP-SAT | Vi phạm ràng buộc, objective, solver status, solve time |
| Mô phỏng | Baseline lịch cố định, kịch bản có seed và phân tích độ nhạy | Tái lập, phân phối chi phí, thiếu tài nguyên, tỷ lệ đạt SLA |

Đo recall điều khoản bắt buộc ≥95%, citation accuracy ≥90%, 0 vi phạm ràng buộc cứng và p95 tính lại <3 giây như mục tiêu tham chiếu proposal. Công bố cỡ mẫu, phần cứng và cấu hình cùng kết quả, kèm giới hạn của mẫu. Đưa trường hợp thiếu căn cứ sang duyệt tay.


## Bảo mật và phạm vi triển khai


Prototype có chế độ local bằng Compose và public demo synthetic bằng Modal. Compose bind cổng backend/frontend vào loopback, giữ PostgreSQL trong mạng nội bộ và đọc secret từ môi trường. Readiness chỉ phản hồi trạng thái tổng quát, kiểm DB bằng câu lệnh `SELECT 1` cố định. Modal chưa cấu hình PostgreSQL nên `/ready` trả 503 với trạng thái `not_configured`; đây không phải phép kiểm sức khỏe của luồng demo. Yêu cầu POST từ trình duyệt bị giới hạn origin chính xác, còn mọi response demo đặt `Cache-Control: no-store`. UI hiển thị văn bản PDF qua React; Nginx và ASGI static host đều có Content Security Policy.

PDF được đọc trong bộ nhớ theo request. Parser chạy ở tiến trình con, có giới hạn kích thước, số trang, lượng văn bản, thời gian, số lượt đồng thời và bộ nhớ trên Linux. Ứng dụng bỏ qua tên tệp khi xử lý. Tài liệu chỉ đi qua bộ đọc và tra cứu từ khóa, các gợi ý giữ trạng thái `UNVERIFIED`. Tính lại kịch bản dùng fixture và không đẩy dữ liệu đi dịch vụ ngoài. Rule engine loại ứng viên thiếu consent phù hợp và backend giữ ràng buộc dù có force-select.

Phạm vi review gồm biên upload, request kịch bản, nguồn dữ liệu, ràng buộc consent, lockfiles và smoke public demo. Tiến trình parser vẫn chạy cùng user hệ thống. Trước khi tiếp nhận dữ liệu nghiệp vụ thật cần hoàn thiện các kiểm soát dưới đây.


| Ranh giới | Kiểm soát dự kiến và ca kiểm |
| --- | --- |
| API và tenant | Xác thực JWT qua thư viện chuẩn, kiểm issuer/audience/thời hạn. Áp dụng RBAC và tenant trên query, file và job. Test truy cập chéo tenant và thao tác sai quyền. |
| Đồng ý chia sẻ | Tối thiểu hóa trường và thời hạn, ghi phạm vi và thu hồi. Test consent hết hạn và partner withdrawal. |
| PDF/scan | Giới hạn kích thước, kiểm loại tệp bằng nội dung, parser cách ly và lưu private. Nội dung tài liệu là dữ liệu. Trích xuất JSON theo schema, đối chiếu nguồn và chặn tác động công cụ từ chỉ dẫn trong PDF. |
| Phê duyệt | Kiểm version và quyền, audit append-only với actor và thời gian. Undo ghi bản mới. Chỉ xuất sau duyệt và kiểm quyền tải. |
| Vận hành | TLS khi chia sẻ, secret store và quyền tối thiểu, log ẩn dữ liệu riêng, retention/backup theo chính sách. Rà quyền sử dụng HSMT, API, thư viện và model. |

Giữ quy tắc theo HSMT, tư cách và pháp luật được chuyên gia xác minh. Cấm dùng hoặc trao đổi giá bí mật của đối thủ, gợi ý thông thầu hoặc phân chia thị trường và chia sẻ ngoài consent. Ép chọn luôn chịu ràng buộc cứng. Việc nộp hồ sơ và cam kết/thay đổi liên danh chính thức thuộc người có thẩm quyền.

## Thiết kế và nguồn tham khảo

Giao diện tham khảo [Refero Styles](https://styles.refero.design/), đặc biệt cách tạo điểm nhấn và phân cấp của [Origin Financial](https://styles.refero.design/style/c60f05ff-2420-4a24-92db-80c4b6a74683), cùng video người dùng cung cấp. Dùng skill `frontend-design` và `interface-design` để chốt bố cục, kiểu chữ, khoảng cách và kiểm lại bằng ảnh chụp trình duyệt. [Baseline UI](https://www.ui-skills.com/skills/ibelick/baseline-ui) và [Better UI](https://www.ui-skills.com/skills/jakubkrehel/better-ui) hướng dẫn nhãn điều khiển, focus, bóng nhiều lớp, hover và chuyển động có mục đích. Skill là hướng dẫn làm việc, còn giao diện được triển khai bằng component và CSS trong repo. Refero là nguồn tham chiếu thị giác. SVG pipeline là bản vẽ gốc theo phong cách Excalidraw, bám theo code đang chạy.

| Thành phần | Lựa chọn và cách áp dụng |
| --- | --- |
| Chữ | Be Vietnam Pro 400/500/600 cho nội dung tiếng Việt; Manrope cho tiêu đề và số liệu. Web self-host font qua Fontsource; app nạp năm weight cần dùng qua Expo Font. Web dùng cỡ nền 15 px, line-height 1,6 và số tabular để số liệu dễ so sánh. |
| Màu và khối | Nền `#eef2ef`, chữ `#1d2c28`, nút `#183f34`, điểm nhấn `#247d6b`. Card radius 20 px, nút 10–12 px. Hai token `--shadow-card` và `--shadow-raised` kết hợp bóng sát cạnh với bóng rộng, nhẹ. |
| Ảnh | `tide.webp` trên web và `tide.jpg` trên app là ảnh trang trí trừu tượng cho khối lợi nhuận. Số liệu, biểu đồ và điều khiển là thành phần thật, đọc từ API. Ảnh chụp trong README dùng để minh họa bản đang chạy. |
| Motion web | `motion/react`: tab và menu dùng shared layout spring 420/34; biểu đồ chuyển bằng `scaleY`; số liệu dùng spring 125/25. Chuyển trang fade 180 ms; lần mở tổng quan xuất hiện theo nhịp 55–150 ms. Khối lợi nhuận có ánh sáng theo chuột và dịch ảnh tối đa 5 px. |
| Motion app | React Native `Animated` cho nền tab trượt, chuyển trang 240 ms và nút co nhẹ khi nhấn; Expo Haptics phản hồi lựa chọn. Giữ vị trí cuộn khi tính lại kết quả. |
| Khả năng sử dụng | Nhãn native, trạng thái nhấn/chờ/lỗi, tooltip biểu đồ khi focus, vùng chạm tối thiểu 44 px trên web mobile. Tôn trọng cài đặt giảm chuyển động; số đọc bởi screen reader là giá trị đích thay vì từng khung animation. |

Khi chỉnh tiếp, chọn một tham chiếu cụ thể, xác định phần muốn học, chốt font/màu/khoảng cách rồi mới thêm chuyển động. Kiểm bằng nội dung và thao tác thật ở desktop/mobile. Kiểm cả trạng thái chưa có kết quả, đang tính và không khả thi. Giấy phép font web được phân phối tại `/font-licenses.txt`.
