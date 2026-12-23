# Phát triển và vận hành

Tài liệu này là nơi tra cứu cách chạy, triển khai, dữ liệu, đánh giá và bảo mật. [README](../README.md) là điểm bắt đầu; [kiến trúc](ARCHITECTURE.md) ghi hợp đồng; [tiến độ](PROGRESS.md) ghi bằng chứng và kế hoạch tích hợp hiện tại.

## Chạy local

Cần Docker Compose v2, hoặc Python 3.11 + uv và Node.js 22.13+ dòng 22 LTS / 24 LTS.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
# Điền POSTGRES_PASSWORD riêng trước khi chạy.
docker compose up --build --wait
```

Mở `http://127.0.0.1:8080`; backend `/docs` ở cổng 8000. `/health` kiểm tiến trình, `/ready` kiểm PostgreSQL bằng `SELECT 1`. Workspace lưu tender, evidence và scenario trong PostgreSQL khi chạy Compose. Dừng bằng `docker compose down`; giữ mật khẩu phù hợp volume đã có.

Repo dùng một `.env` ở thư mục gốc cho cấu hình local và `.env.example` làm mẫu cho Git. `GEMINI_API_KEY` là khóa dùng chung; `GEMINI_OCR_API_KEY` và `GEMINI_LIVE_CONTROL_API_KEY` dành cho hai luồng cần khóa riêng. Cả ba biến có thể để trống. Compose chỉ truyền chúng vào backend. Các luồng demo hiện tại chưa gọi Gemini.

Chạy phát triển với hai terminal:

```powershell
Set-Location backend
uv python install 3.11
uv sync --locked --all-packages
uv run --locked --package bidnexus --env-file ../.env python -m uvicorn bidnexus.main:app --reload
```

```powershell
Set-Location frontend/web
npm ci
npm run dev
```

Workspace local lưu vào PostgreSQL nếu đã cấu hình, nếu không dùng SQLite tại `artifacts/bidnexus-workspace.sqlite3` tương đối với thư mục khởi động. Có thể đặt `WORKSPACE_DB_PATH` để dùng đường dẫn riêng. Cùng URL/host và hồ sơ trình duyệt giữ cookie phiên. Xóa cookie sẽ mất quyền truy cập các bản ghi của phiên đó.

Vite mặc định gọi backend `127.0.0.1:8000`; cấu hình `BIDNEXUS_BACKEND_URL` nếu đổi địa chỉ. Khi dùng PostgreSQL ngoài Compose, điền địa chỉ và thông tin kết nối tương ứng vào `.env`. Sau khi đổi thư mục, nếu launcher `.venv` giữ đường dẫn cũ, tạo lại môi trường bằng `uv venv --clear` rồi `uv sync --locked --all-packages`.

## Expo Go

Từ `frontend/app`, chạy `npm ci` rồi `npm start` để mở Metro. Dùng Expo Go tương thích SDK 58 trên điện thoại cùng Wi-Fi và quét QR của Metro. Giữ terminal chạy trong lúc dùng app. Sau khi thay đổi mạng, quét lại QR mới. Nếu máy đang chạy một phiên Metro cho app này, có thể dùng luôn địa chỉ `exp://` của phiên đó.

Ứng dụng native gọi API HTTPS của Modal trong `api.ts`. Tổng quan dùng danh mục vừa tính. Kịch bản cho phép thay nhân sự, tăng chi phí B theo bước 10 triệu đồng và ép chọn gói. Liên danh tính lại khi Y hoặc Z rút. Hồ sơ đọc PDF mẫu hoặc gửi PDF thử nghiệm tối đa 5 MiB lên server. Workflow workspace web dùng session local, còn app native hiện vẫn tập trung vào demo synthetic. Expo Go chạy qua Metro trên máy phát triển.

```powershell
npm run typecheck
npx expo-doctor
npx expo export --platform android
npx expo export --platform ios
```

## Kiểm tra

```powershell
Push-Location backend
uv run --locked --all-packages ruff check .
uv run --locked --all-packages python -m pytest
Pop-Location
Push-Location frontend/web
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

Sau mỗi thay đổi, chạy kiểm tra local, deploy lại và chạy smoke bằng URL CLI trả về. Deploy web và push Git là hai thao tác riêng. Image dựng frontend bằng Node 22, cài backend từ nguồn và dùng dependency Python khóa từ uv. Khi đổi dependency backend, tái tạo danh sách deploy từ thư mục `backend`:

```powershell
uv export --locked --package bidnexus --no-dev --no-emit-workspace --no-hashes --format requirements-txt --output-file ../deploy/requirements.txt
```

Web dùng CPU 1 core, RAM 1 GiB, tối đa 2 container và tự thu về 0 khi không hoạt động; không có GPU hay Volume. Cold start có thể cần chờ. Khi đổi tài khoản hoặc URL, đặt `$env:BIDNEXUS_PUBLIC_ORIGIN` bằng HTTPS origin chính xác trước khi deploy, rồi chạy smoke trên URL mới. Origin gồm hậu tố vùng như `.us-east.modal.run`; không dùng URL đoán. Muốn thử `modal serve`, lấy URL preview rồi đặt origin preview tương ứng và khởi động lại; bản deploy hiện tại mặc định chỉ nhận browser POST từ URL production.

Bản web đã triển khai trên Modal phục vụ demo synthetic. Workflow workspace của bản tích hợp chạy local. Khi backend của bản tích hợp chạy với `DEMO_PUBLIC_ORIGIN`, các route lưu tender và scenario trả `WORKSPACE_LOCAL_ONLY`. Chỉ sử dụng PDF thử nghiệm phi nhạy cảm theo khả năng upload được cấu hình. Không đặt Modal token vào repo hoặc frontend. Readiness PostgreSQL có thể chưa cấu hình trong chế độ demo; `/health` và API synthetic vẫn là phép kiểm chức năng.

Fine-tuning là tác vụ riêng ở mốc sau: xác nhận dataset/split, model license, GPU và ngân sách; dùng Volume riêng cho checkpoint, manifest và cấu hình resume. Lệnh deploy web hiện tại không huấn luyện mô hình.

## Dữ liệu và quyền sử dụng


Repo có fixture nghiệm thu A/B/C và X/Y/Z, PDF mẫu có thể xác minh trực tiếp và bộ sinh theo seed cho 20 doanh nghiệp, 8 gói thầu và 5 ca stress. Xem cách tái tạo tại [data/README.md](../data/README.md). Chưa thu HSMT hay dữ liệu doanh nghiệp thật trong repo. Mục tiêu pilot gồm 5–10 HSMT có quyền sử dụng, tập nhãn điều khoản, cặp query–evidence và kiểm tra dữ liệu synthetic theo giả định nghiệp vụ.

1. Tra cứu EGP qua chức năng được phép. Đối chiếu mã thông báo và phiên bản mới nhất. Ghi nhận nguồn và quyền tái sử dụng trước khi tải, chia sẻ hoặc gửi nhà cung cấp OCR. Thông báo công khai được ghi đúng loại nguồn.
2. Lưu bản gốc private với manifest có source_type, source_url (nếu có), collected_at, document_version, checksum, usage_permission, synthetic, verification_status. Lưu seed và phiên bản generator cho dữ liệu giả lập. Ghi lại tình trạng quyền và loại bỏ bản trùng theo ID, phiên bản và checksum.
3. Chuẩn hóa Unicode, bảo toàn số trang/bảng, lưu lineage đến file gốc. Che hoặc loại dữ liệu cá nhân trước khi đưa vào bộ làm việc được chia sẻ. Kiểm trang trắng, lỗi OCR, ngôn ngữ và nguồn thiếu.
4. Gắn nhãn nhân sự, kinh nghiệm, chứng chỉ, thiết bị, tài chính, thời hạn, loại khác, bắt buộc và phạm vi áp dụng. Gắn evidence đúng trang. Hai người soát điều khoản khó khi có reviewer. Ghi bất đồng và trạng thái chưa xác minh.
5. Chia train/validation/test theo document ID và giữ các phiên bản cùng tender trong một split để chống leakage. Với 10 hồ sơ có thể dùng 6/2/2. Với tập nhỏ hơn, ghi giới hạn và dùng đánh giá thăm dò theo hồ sơ. Giữ dữ liệu synthetic ngoài báo cáo chất lượng trên HSMT thật.

HSMT, hồ sơ năng lực thật, model và vector index lưu ngoài Git. Tách nguồn riêng tư khỏi fixture được cấp phép. Dùng [fixture demo](../data/synthetic/demo-cases.json) cho test kỹ thuật.


## Đánh giá


Pilot với HSMT được cấp quyền chưa có tập nhãn hay kết quả benchmark. Định nghĩa run manifest gồm run ID, commit, môi trường, seed, dataset/split manifest, model/checkpoint, cấu hình, thời gian và đường dẫn kết quả. Đo các biến thể trên cùng tập test giữ riêng theo hồ sơ. Lưu kết quả thô để truy lại lỗi theo trang. Chỉ báo chỉ số đã chạy và phân biệt tập thật với synthetic.

| Nhiệm vụ | Biến thể | Metrics |
| --- | --- | --- |
| OCR | PDF parser và VNPT SmartReader trên scan/bảng | CER, WER, tỷ lệ trang đọc được |
| Phân loại | Keyword/regex, PhoBERT frozen + classifier head, fine-tuned PhoBERT | Precision, recall, F1, macro-F1, confusion matrix, mandatory-clause recall |
| Retrieval | BM25, BGE-M3, hybrid, hybrid + bge-reranker-v2-m3 | Recall@K, MRR, nDCG@K, p50/p95 latency |
| LLM extraction | Structured extraction với schema và bằng chứng, đánh giá lỗi phủ định và trang | Field-level F1, exact match, citation accuracy, schema validation rate, hallucination error rate |
| Tối ưu | Greedy, brute force quy mô nhỏ, CP-SAT | Vi phạm ràng buộc, objective, solver status, solve time |
| Mô phỏng | Baseline lịch cố định, kịch bản có seed và phân tích độ nhạy | Tái lập, phân phối chi phí, thiếu tài nguyên, tỷ lệ đạt SLA |

Các ngưỡng recall điều khoản bắt buộc ≥95%, citation accuracy ≥90% và p95 tính lại <3 giây là mục tiêu tham chiếu, chưa phải kết quả. Bảng trạng thái chỉ ghi `NOT MEASURED` khi chưa có ground truth hoặc người thử nghiệm. Công bố cỡ mẫu, phần cứng, cấu hình và dữ liệu cùng kết quả. Đưa trường hợp thiếu căn cứ sang duyệt tay.

### Đo technical metrics của workflow hiện tại

Ca integration synthetic in ra JSON có thời gian xử lý PDF, throughput upload tuần tự, thời gian tính và tính lại, thời gian tối ưu, giá sàn trước/sau và số vi phạm ràng buộc được kiểm:

```powershell
Set-Location backend
uv run --locked --all-packages pytest -q -s full-stack/tests/integration/test_workspace_api.py::test_workload_changes_portfolio_approval_export_and_restart
```

Các số này chỉ mô tả máy chạy test, PDF synthetic và SQLite/TestClient. Khi có corpus được cấp quyền, lưu cùng run manifest, commit, seed và môi trường. Để so sánh manual screening với AI-assisted screening, chọn cùng tập HSMT và cùng tiêu chí. Reviewer thủ công ghi thời gian, nhãn điều khoản, trang và lý do. Luồng trợ lý ghi cùng trường cộng với thời gian model, rồi đối chiếu mandatory-clause recall, extraction accuracy, citation accuracy, tỷ lệ cần sửa và thời gian duyệt. Chia theo document/tender, giữ các phiên bản cùng gói trong một split và không dùng kết quả synthetic thay cho ground truth thật.


## Skill cho ML và hệ thống

Đã khảo sát [Machine Learning trên mdskills](https://www.mdskills.ai/tags/machine-learning) và đối chiếu nội dung với repo gốc. Cài chọn lọc chín skill vào thư mục Codex mặc định `~/.codex/skills`; các skill mới có hiệu lực từ lượt hội thoại tiếp theo. Đây là hướng dẫn cho agent, không cài thư viện training vào ứng dụng hoặc cung cấp model đã huấn luyện.

Nguồn **HF** là repo chính chủ [huggingface/skills](https://github.com/huggingface/skills/tree/a36995947892afcd42e27f168c9d9962f54ff273), cố định tại `a36995947892afcd42e27f168c9d9962f54ff273`. Nguồn **WS** là bộ cộng đồng [wshobson/agents](https://github.com/wshobson/agents/tree/9b7e23a38c2224c4e5d04bcda73b690a529f9e97), cố định tại `9b7e23a38c2224c4e5d04bcda73b690a529f9e97`.

| Skill | Nguồn | Áp dụng cho BidNexus |
| --- | --- | --- |
| `train-sentence-transformers` | HF | Embedding retrieval và CrossEncoder reranker: chọn loss theo dữ liệu, hard negatives, evaluator, baseline, smoke test và resume. |
| `trl-training` | HF | Fine-tune LLM bằng SFT/LoRA hoặc preference training khi có dữ liệu đúng dạng; không dùng làm pipeline PhoBERT classification. |
| `huggingface-datasets` | HF | Khảo sát metadata, split, hàng dữ liệu và Parquet qua Dataset Viewer; không thay quy trình kiểm quyền và chia hồ sơ nội bộ. |
| `huggingface-trackio` | HF | Ghi và đọc metric từng run; khởi đầu với log nội bộ, chưa bật Space đồng bộ. |
| `hf-cli` | HF | Kiểm model/dataset, tải revision cố định, quản lý cache; tra `--help` theo CLI thực tế trước khi dùng lệnh. |
| `llm-evaluation` | WS | Thiết kế bộ kiểm trích xuất/RAG, regression và đánh giá người; ưu tiên độ đúng schema, nguồn và trang của HSMT. |
| `architecture-patterns` | WS | Ranh giới module, chiều dependency và adapter; áp dụng trong modular monolith hiện tại. |
| `api-design-principles` | WS | REST, validation, mã lỗi, phân trang và hợp đồng OpenAPI cho FastAPI. |
| `python-testing-patterns` | WS | Pytest, fixture, mock ranh giới dịch vụ, ca biên và async theo cấu trúc test hiện có. |

Kết hợp với các skill đã có: `hackathon-guarded-data` cho provenance/split, `hackathon-test-evidence` cho bằng chứng chạy, `modal-run-lifecycle` cho vòng đời job và `repo-file-lifecycle` cho checkpoint/artifact. Đọc đầy đủ các reference bắt buộc của skill được chọn trước khi viết code. Các ví dụ cần chỉnh theo phiên bản thư viện, dữ liệu và contract thực tế; không sao chép cả scaffold vào repo.

### Chọn đúng quy trình huấn luyện

- **PhoBERT phân loại điều khoản:** dùng Transformers sequence classification, đúng tokenizer và bước tách từ theo model card. So keyword/regex và frozen encoder + classifier với fine-tune; đo macro-F1, từng lớp và mandatory-clause recall. Xác định single-label hay multi-label từ hướng dẫn gắn nhãn trước khi chọn loss. TRL không phải trainer cho nhiệm vụ này.
- **Embedding và reranker:** dùng `train-sentence-transformers`, tạo query–evidence và negative từ split train. Đánh giá BM25, BGE-M3 nguyên bản, hybrid và reranker trên cùng corpus/split bằng Recall@K, MRR, nDCG@K cùng latency. Kiểm hỗ trợ kiến trúc, pooling, prefix và độ dài của checkpoint cụ thể; không mặc định generic trainer giữ đủ dense/sparse/multivector của BGE-M3. Thay NanoBEIR tiếng Anh trong mẫu bằng tập HSMT tiếng Việt khi báo chất lượng sản phẩm.
- **LLM trích xuất:** dùng `trl-training` khi đã có cặp đầu vào–đầu ra được duyệt và baseline prompt/RAG. Ưu tiên SFT/LoRA khi phù hợp tài nguyên; DPO/GRPO cần dữ liệu preference/reward và mục tiêu riêng. Đo field F1, schema validity, citation/page accuracy và unsupported-claim rate; LLM judge hoặc ROUGE đơn lẻ không đủ xác nhận đúng điều kiện HSMT.

Khi bắt đầu milestone model, thực hiện theo thứ tự:

1. Kiểm quyền, nhãn, phiên bản và trùng lặp; chia theo tender/document, giữ các phiên bản cùng gói trong một split. Khóa test, chỉ chọn hyperparameter/threshold bằng validation. Không chia ngẫu nhiên các chunk của cùng hồ sơ qua train/test.
2. Lưu baseline và manifest theo [schema hiện có](../backend/ai/configs/experiment.schema.json): commit, seed, dataset/split, môi trường, cấu hình và kết quả. Pin thêm model revision, tokenizer, preprocessing và dependency trong cấu hình được dẫn bởi manifest.
3. Kiểm tiny batch/overfit và smoke run `max_steps=1` trước job dài; kiểm tensor/label, evaluator và đường dẫn lưu. Dùng tập nhỏ để kiểm kỹ thuật, không dùng điểm smoke làm benchmark.
4. Với Modal, tạo job GPU riêng có thời gian tối đa, ngân sách, checkpoint trên Volume và resume; không gắn training vào web CPU hiện tại. Chọn batch/precision/LoRA theo GPU và phiên bản thư viện đã khóa, không tự mở sweep hay tăng quy mô.
5. Chọn checkpoint bằng validation; so với baseline trên test đã khóa sau khi chốt cấu hình. Ghi lỗi theo trang/lớp, cỡ mẫu, latency, bộ nhớ/chi phí và giới hạn. Đổi model hoặc reindex chỉ sau khi kiểm contract, chất lượng và cách rollback.

### Quy tắc khi dùng và cập nhật skill

Mẫu sentence-transformers có public Hub push cuối run; Trackio có thể tự tạo Space công khai; skill datasets có ví dụ upload agent session. Với repo này, bỏ bước `push_to_hub` và tự tạo Space khỏi script được áp dụng, dùng `report_to="none"` hoặc tracker nội bộ đã cấu hình. Không upload lịch sử phiên Codex/Claude. Nếu nhiệm vụ sau có chia sẻ artifact, dùng đích được chỉ định và thiết lập private phù hợp. Đây là điều chỉnh cho các mặc định cụ thể của upstream; bản skill cài đặt vẫn giữ nguyên để đối chiếu nguồn.

Không thay shared Pydantic contract theo ví dụ entity thuần Python hoặc tạo microservice chỉ để khớp mẫu kiến trúc. Giữ `/api/v1` và cập nhật cả caller khi được giao đổi API. Chỉ thêm test chứng minh hành vi có ý nghĩa. Skill không thay quyền sử dụng dữ liệu, bằng chứng benchmark hoặc review mã.

Cài lại trên máy khác bằng helper có sẵn của Codex, giữ nguyên cả thư mục reference/script:

```powershell
$skillInstaller = Join-Path $env:USERPROFILE '.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py'
python $skillInstaller --repo huggingface/skills --ref a36995947892afcd42e27f168c9d9962f54ff273 --path `
  skills/trl-training skills/train-sentence-transformers skills/huggingface-datasets `
  skills/huggingface-trackio skills/hf-cli
python $skillInstaller --repo wshobson/agents --ref 9b7e23a38c2224c4e5d04bcda73b690a529f9e97 --path `
  plugins/backend-development/skills/architecture-patterns `
  plugins/backend-development/skills/api-design-principles `
  plugins/llm-application-dev/skills/llm-evaluation `
  plugins/python-development/skills/python-testing-patterns
```

Helper dừng nếu thư mục đích đã tồn tại. Khi cập nhật, kiểm diff upstream và reference/script, cài revision mới vào thư mục staging ngoài vùng tự nhận skill bằng `--dest`, so hash với nguồn rồi mới thay đúng skill đã chọn. Giữ thay đổi cục bộ và bản có thể khôi phục; cập nhật SHA cùng bằng chứng ở đây và PROGRESS. Không tự cập nhật toàn bộ từ nhánh `main`. Nếu cấu hình Codex ở nơi khác, điều chỉnh đường dẫn helper/`--dest` theo máy.

Không chọn `ml-pipeline-workflow` ở revision WS trên vì chỉ có `SKILL.md` trong khi nội dung dẫn tới reference/asset không tồn tại. Không cài các bộ agent tự vận hành diện rộng từ catalog. Tên cũ `hugging-face-model-trainer`/`hugging-face-evaluation` không còn là thư mục trong revision HF đã kiểm; dùng đúng các skill hiện tại trong bảng.

## Bảo mật và phạm vi triển khai


Prototype có chế độ local bằng Compose và public demo synthetic bằng Modal. Compose bind cổng backend/frontend vào loopback, giữ PostgreSQL trong mạng nội bộ và đọc secret từ môi trường. Readiness chỉ phản hồi trạng thái tổng quát, kiểm DB bằng câu lệnh `SELECT 1` cố định. Modal chưa cấu hình PostgreSQL nên `/ready` trả 503 với trạng thái `not_configured`; đây không phải phép kiểm sức khỏe của luồng demo. Yêu cầu POST từ trình duyệt bị giới hạn origin chính xác, còn mọi response demo đặt `Cache-Control: no-store`. UI hiển thị văn bản PDF qua React; Nginx và ASGI static host đều có Content Security Policy.

PDF được đọc trong bộ nhớ theo request. Parser chạy ở tiến trình con, có giới hạn kích thước, số trang, lượng văn bản, thời gian, số lượt đồng thời và bộ nhớ trên Linux. Ứng dụng bỏ qua tên tệp khi xử lý. Workflow workspace lưu page evidence và requirement version trong local store, còn các gợi ý vẫn giữ trạng thái `UNVERIFIED` cho đến khi người dùng xác minh. Các route demo cũ vẫn dùng fixture để regression. Rule engine loại ứng viên thiếu consent phù hợp và backend giữ ràng buộc dù có force-select.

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

Đọc [kinh nghiệm thiết kế web](../frontend/web/DESIGN.md) trước khi sửa giao diện. Tài liệu ghi nguồn tham khảo, vai trò từng skill, font, token, cách làm kính/giọt nước, motion, lỗi đã gặp và quy trình kiểm browser. Web dùng Be Vietnam Pro cho nội dung, Manrope cho tiêu đề; sidebar và điều khiển nổi mô phỏng Liquid Glass bằng CSS, giọt nước là SVG gốc. Số liệu và biểu đồ lấy từ API.

App Expo dùng React Native `Animated`, Expo Haptics và ảnh `tide.jpg` riêng. Thay đổi web không tự thay đổi vật liệu native. [SVG pipeline](assets/pipeline.svg) trong README dùng Excalifont của Excalidraw, đã xuất chữ thành vector để hiển thị nhất quán khi nhúng ảnh. Nguồn font, revision và SIL Open Font License 1.1 nằm trong metadata của SVG; nhãn đọc được trong `aria-label`, còn đổi hình chữ cần xuất lại outline. Sơ đồ phản ánh luồng đang triển khai. Bằng chứng và giới hạn kiểm thử của từng bản nằm trong [PROGRESS.md](PROGRESS.md).
