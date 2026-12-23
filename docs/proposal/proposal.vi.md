# BidNexus AI · Nộp nhiều gói hơn, trúng nhiều hơn, không tăng người

**Proposal Vòng 1** · VNPT AI Hackathon 2026 · Track 1 The Dreamer · **Đề 06 Bidding** · Bản 23/12/2026

> **Tóm tắt.** Nhà thầu dịch vụ phi tư vấn thâm dụng lao động (vệ sinh, bảo vệ, cây xanh, vận hành tòa nhà) luôn kẹt giữa hai lựa chọn. Nộp ít thì nhân sự rảnh. Nộp nhiều thì có tuần trúng dồn, thiếu người, phải bỏ thầu hoặc làm ẩu. BidNexus AI trả lời câu hỏi: **"tuần này nộp những gói nào, ở mức giá nào, để lãi kỳ vọng cao nhất mà xác suất vỡ năng lực dưới α?"** Hệ thống có ba trụ cột: (1) đọc HSMT bằng SmartReader và LLM, mỗi điều khoản phải có trích dẫn khớp đúng trang; (2) mô hình xác suất trúng theo từng mức giá; (3) tối ưu danh mục có ràng buộc xác suất (chance-constrained CP-SAT), tức "overbooking" như hãng bay, có liên danh dự phòng. Ba trụ cột xây trên MVP đang chạy: luồng PDF → xác minh → tối ưu → duyệt → DOCX. Bản đầu của trụ cột (3) đã chạy trên web với dữ liệu giả định. Toàn bộ có 122 test backend đạt.

## 1. Tính phù hợp

### 1.1 Đề bài và cách BidNexus trả lời

Đề 06 yêu cầu AI giúp doanh nghiệp *tiếp cận nhiều cơ hội hơn và tăng khả năng thắng thầu mà không tăng nguồn lực tương ứng*. Mỗi vế của đề bài ứng với một trụ cột.

| Vế đề bài | Rào cản hiện tại | Trụ cột BidNexus |
| --- | --- | --- |
| Tiếp cận nhiều cơ hội hơn | Đọc tay mỗi HSMT; tiêu chí nằm cả ở PDF lẫn webform E-HSMT (TT 79/2025/TT-BTC); nhiều bản scan | ① Đọc HSMT có trích dẫn trang, phát hiện điều khoản hạn chế cạnh tranh |
| Tăng khả năng thắng | Đặt giá theo cảm tính, không biết mỗi mức giá có xác suất trúng bao nhiêu | ② Đường cong P(win) theo tỉ lệ giá dự thầu / giá gói |
| Không tăng nguồn lực | Sợ trúng dồn nên tự giới hạn số gói nộp | ③ Danh mục overbooking theo năng lực từng tuần, có liên danh dự phòng |

### 1.2 Đối tượng

- **Khách hàng:** SME nhà thầu dịch vụ phi tư vấn thâm dụng lao động. Ngành vệ sinh công nghiệp là ngành đầu tiên. Ở ngành này, nguồn lực chính là số người theo ca và tuần, hợp đồng thường kéo dài 12 tháng và biên lợi nhuận mỏng.
- **Người dùng:** trưởng phòng dự thầu đọc HSMT và đặt giá, giám đốc vận hành quản lý lịch người và thiết bị, giám đốc duyệt danh mục.

### 1.3 Phân tích vấn đề

1. **Cạnh tranh làm mỗi gói không chắc trúng.** Năm 2025 mỗi gói qua mạng có bình quân 2,78 nhà thầu [3]. Nếu các nhà thầu ngang sức, xác suất trúng một gói khoảng 1/2,78 ≈ 36%. Trong mẫu 8 gói vệ sinh thật mà nhóm đã thu (Hà Nội, TP.HCM, Đà Nẵng), có 23 lượt dự thầu và 8 lượt trúng, tức 35%. Vì vậy câu hỏi "nếu trúng hết thì có làm nổi không" ít khi xảy ra. Câu hỏi thật là **nộp bao nhiêu gói để kỳ vọng lãi cao mà rủi ro trúng dồn vẫn chấp nhận được**.
2. **Giá là biến quyết định nhưng chưa được định lượng.** Trong 8 gói trên, tỉ lệ giá trúng / giá gói có trung vị 0,812 và dao động từ 0,617 đến 0,999. Mẫu còn nhỏ, nhưng đủ thấy biên đặt giá rất rộng.
3. **Đọc hồ sơ tốn công và dễ sót.** HSMT TNH công khai mà nhóm thu dài 61 trang và scan toàn bộ. Các yêu cầu vận hành nằm rải ở trang 42–43, như có mặt trong 15 phút khi có sự cố và thay người trong 2 giờ. Những yêu cầu này quyết định nhu cầu nhân sự, tức quyết định năng lực.
4. **Điều khoản hạn chế cạnh tranh.** Luật Đấu thầu 22/2023/QH15, Điều 44 khoản 3 cấm HSMT nêu điều kiện hạn chế nhà thầu. Khoản 4 quy định các nội dung đó vô hiệu. Nhà thầu SME thường không đủ người rà pháp lý để kịp kiến nghị làm rõ.

### 1.4 Xác thực vấn đề: đã có và chưa có

| Bằng chứng | Trạng thái |
| --- | --- |
| Số liệu hệ thống 2025: 2,78 nhà thầu mỗi gói, 106.113 gói qua mạng [2][3] | Nguồn công khai |
| 8 gói, 23 lượt dự thầu thật, link nguồn cho từng dòng (`data/market/`); 3 gói có đủ giá của mọi nhà thầu (9 lượt, gồm 6 lượt trượt) | Đã thu, mẫu nhỏ |
| 1 HSMT TNH 61 trang scan và 4 E-HSMT dạng PDF có lớp chữ; 19 nhãn nháp trên 5 hồ sơ | Đã thu, **chưa duyệt chéo, chưa phải nhãn gold** |
| Phỏng vấn người làm thầu theo bộ câu hỏi `data/interviews/guide.md` | **Chưa có cuộc nào được ghi nhận.** Mục tiêu: 3 cuộc trước 26/12, 5–8 cuộc trước Vòng 2 |

Ba giả thuyết sẽ được kiểm qua phỏng vấn. Mỗi giả thuyết có tiêu chí bác bỏ rõ ràng:

- **H1.** Doanh nghiệp từng bỏ qua gói phù hợp vì sợ trúng dồn. *Bác bỏ* nếu dưới một nửa số người được hỏi xác nhận.
- **H2.** Đọc một HSMT mất từ nửa ngày công trở lên.
- **H3.** Doanh nghiệp sẵn sàng trả phí tháng cho công cụ. Mức chi trả hỏi qua cột `willingness_to_pay_vnd_month`.

## 2. Giá trị đề xuất và tiềm năng

### 2.1 Giá trị cho khách hàng

- **Nhiều cơ hội hơn với cùng đội ngũ.** Rút thời gian đọc HSMT. Danh mục cho phép nộp vượt năng lực danh nghĩa trong ngưỡng rủi ro đã chọn.
- **Trúng nhiều hơn mà không phá giá.** Hệ thống gợi ý mức giá tối đa hóa lãi kỳ vọng. Giá sàn được tính từ dự toán chi phí thật.
- **Ít sự cố hơn.** Biết trước tuần nào có thể thiếu người và đã có liên danh hoặc thầu phụ dự phòng có consent.
- **Chỉ số tác động sẽ đo trong pilot** (chưa có số liệu): số gói nộp mỗi tháng với cùng đội, tỉ lệ trúng, số tuần vỡ năng lực, thời gian đọc một HSMT.

### 2.2 TAM-SAM-SOM

| Lớp | Định nghĩa | Số liệu và nguồn |
| --- | --- | --- |
| **TAM** | Toàn bộ nhà thầu trên Hệ thống mạng đấu thầu quốc gia | 220.360 nhà thầu đăng ký. Năm 2025 có 106.113 gói qua mạng, giá trị khoảng 1,2 triệu tỷ đồng [2] |
| **SAM** | Nhà thầu dịch vụ phi tư vấn thâm dụng lao động: vệ sinh (VSIC 8121/8129), bảo vệ, cây xanh, vận hành tòa nhà | **Đang thu**: số doanh nghiệp theo mã VSIC, giao với số đã từng dự thầu |
| **SOM** | Phần SAM tiếp cận được trong 1–2 năm qua kênh VNPT | Công thức: SAM × tỉ lệ tiếp cận qua kênh × tỉ lệ chuyển đổi. **SOM cần xác thực, chưa chốt số.** Mục tiêu năm đầu: pilot với 2–3 doanh nghiệp |

Số liệu 2025 là của toàn hệ thống, không đại diện trực tiếp cho ngành vệ sinh. Nhóm sẽ thay bằng số theo VSIC và kết quả phỏng vấn trước Vòng 2.

### 2.3 Mô hình kinh doanh

- **Kênh bán là lợi thế khi đi cùng VNPT.** Mọi nhà thầu đấu thầu qua mạng đều cần chữ ký số. BidNexus có thể bán kèm VNPT-CA, VNPT Invoice và chạy trên VNPT Cloud.
- **Các gói dịch vụ:**
  - Freemium: đọc 3 HSMT mỗi tháng.
  - Pro: thuê bao theo số gói phân tích mỗi tháng.
  - Phí theo kết quả: phần trăm nhỏ trên hợp đồng trúng. Mô hình này cần rà pháp lý trước khi áp dụng.
- Mức giá từng gói sẽ chốt sau khi có dữ liệu mức sẵn sàng chi trả từ phỏng vấn.

## 3. Đổi mới sáng tạo

### 3.1 Ý tưởng cốt lõi: overbooking cho nhà thầu

Hãng bay bán vé vượt số ghế vì biết tỉ lệ khách không đến. Nhà thầu cũng có thể nộp vượt năng lực vì biết tỉ lệ trúng. Điều kiện là đo được xác suất trúng và có phương án dự phòng khi trúng nhiều.

**Ví dụ minh họa** (giả định, không phải số đo). Đội có 12 người, mỗi gói cần 4 người, lãi 60 triệu VND mỗi gói, xác suất trúng 30%, các gói độc lập. Bảng dưới tính bằng phân phối nhị thức.

| Số gói nộp | Lãi kỳ vọng | P(cần hơn 12 người) |
| --- | --- | --- |
| 3 (tư duy "chỉ nộp vừa sức") | 54 triệu | 0% |
| 4 | 72 triệu | 0,8% |
| 5 | 90 triệu | 3,1% |
| 6 | 108 triệu (gấp đôi) | 7,0% |

Lãi kỳ vọng trong bảng chưa trừ chi phí xử lý phần vượt. Mô hình thật đưa chi phí đó và phương án liên danh hoặc thầu phụ dự phòng vào hàm mục tiêu (mục 4.3).

### 3.2 So sánh với đối thủ

| Năng lực cốt lõi | DauThau.info | Lucius / AutogenAI / Altura | **BidNexus** |
| --- | --- | --- | --- |
| Săn tin, phân loại gói | Có (AI phân loại) [4] | Có | Dùng lại nguồn công khai |
| Thống kê giá đối thủ | Có (gói VIP3) [5] | Một phần | Có |
| Trích điều khoản có trang nguồn, chặn khi thiếu căn cứ | Không thấy | Có (tiếng Anh, EU/US) [6] | **Có, tiếng Việt, theo webform TT 79/2025** |
| Phát hiện điều khoản hạn chế cạnh tranh, nháp kiến nghị | Không thấy | Không thấy | **Có** |
| Xác suất trúng theo từng mức giá | Không thấy | Không công bố | **Có** |
| Chọn danh mục nhiều gói theo năng lực từng tuần | Không thấy | Không thấy (đánh giá từng gói) | **Có** |
| Overbooking có ràng buộc rủi ro, liên danh dự phòng | Không thấy | Không thấy | **Có** |

Cột BidNexus mô tả sản phẩm hướng tới ở Vòng 2; phần đã chạy ghi ở mục 5.3. Phần về đối thủ dựa trên tài liệu công khai, ghi ở mục Nguồn. Nhóm chưa dùng thử bản trả phí và sẽ đính kèm ảnh chụp làm bằng chứng.

### 3.3 Khác biệt trên 30% tính năng cốt lõi

- Có 4 trên 7 năng lực cốt lõi (57%) chưa thấy ở bất kỳ đối thủ nào.
- Nếu bỏ ra một năng lực còn tranh cãi, vẫn còn 3/7 (43%), trên ngưỡng 30%.
- BidNexus không thay DauThau.info. Hai bên bổ sung cho nhau: DauThau.info là nguồn tin, BidNexus là lớp ra quyết định danh mục theo năng lực.

## 4. Phương pháp AI

### 4.1 Đọc HSMT: SmartReader OCR → LLM → kiểm trích dẫn → rule engine

1. **Nạp hồ sơ** (đã chạy). Mỗi PDF gắn vào một gói, có checksum và phiên bản. Hệ thống không gán số trang giả. Bước tiếp theo là lưu tiêu chí nhập trên webform với `source_type=webform` và vị trí bảng/dòng.
2. **OCR.** Trang không có lớp chữ hiện trả `NEEDS_OCR` (đã chạy). Adapter SmartReader (VNPT) trả văn bản theo trang và cấu hình bằng biến môi trường. Mã đã có test với phản hồi giả lập. Định dạng gọi thật chờ tài liệu tích hợp và quyền truy cập từ Ban tổ chức.
3. **Trích xuất bằng LLM.** Đầu tiên chọn trang ứng viên theo tiêu đề mục và từ khóa. Sau đó SmartBot hoặc LLM ngoài trích ra JSON theo schema `VerifiedRequirement`: loại, toán tử, ngưỡng, đơn vị, bắt buộc, phạm vi áp dụng, `page_number`, `evidence_text`. Nội dung PDF luôn được coi là dữ liệu, không phải chỉ dẫn, để chống prompt injection. Hiện có adapter Gemini, đã chạy thử trên một PDF tổng hợp hai trang và trả 6 trích dẫn khớp trang. Phép thử này chỉ kiểm adapter. Bước LLM chưa nối vào API và chưa đo trên hồ sơ thật.
4. **Kiểm trích dẫn** (điểm khác biệt). `evidence_text` phải khớp với văn bản của đúng trang đã khai, sau khi chuẩn hóa. Ngưỡng và đơn vị phải nằm trong đoạn trích. Không khớp thì gợi ý bị loại kèm lý do, như sai trang hoặc ngưỡng không có trong đoạn trích (đã có mã và test). Gợi ý qua được bước này vẫn là `UNVERIFIED`. Điều khoản bắt buộc chưa xác minh cho kết quả `UNKNOWN` và chặn quyết định cho tới khi người dùng xác minh (luật chặn này đã chạy).
5. **Rule engine.**
   - Eligibility tất định: so điều khoản đã xác minh với năng lực doanh nghiệp (đã chạy).
   - Bộ phát hiện điều khoản có thể hạn chế cạnh tranh: 8 luật dựa trên Luật Đấu thầu Điều 44 khoản 3 (đã chạy trên web). Ví dụ: số nhân sự hoặc thiết bị vượt xa nhu cầu ước tính, doanh thu hoặc hợp đồng tương tự lớn so với gói, bắt buộc khảo sát hiện trường, chỉ định thương hiệu hay xuất xứ. Mỗi cờ có căn cứ pháp lý và một bản nháp đề nghị làm rõ để người dùng duyệt. Các ngưỡng là giả định của nhóm, chưa có người làm pháp lý duyệt. Đối chiếu với mẫu TT 79/2025 và luật về giới hạn địa bàn là bước tiếp theo.

### 4.2 Mô hình xác suất trúng P(win)

- **Mục tiêu.** Ước lượng P(win | r, x), với r là tỉ lệ giá dự thầu / giá gói, x gồm bên mời thầu, tỉnh, lĩnh vực, hình thức và phương thức.
- **Dữ liệu.** Biên bản mở thầu qua mạng công khai giá của mọi nhà thầu, kể cả bên trượt [7].
- **Mô hình.** Bắt đầu bằng hồi quy logistic vì dễ giải thích, có đo đường hiệu chỉnh (đã có mã và test). Chỉ chuyển sang gradient boosting khi dữ liệu đủ lớn.
- **Gợi ý giá.** Chọn r\* tối đa (r·G − C)·P(win | r, x), với G là giá gói và C là chi phí. Giá không được thấp hơn giá sàn mà dự toán hiện có đã tính.
- **Chống rò rỉ.**
  - Không dùng giá trúng và số nhà thầu tham dự thực tế làm feature, vì lúc nộp chưa biết.
  - Số đối thủ được thay bằng kỳ vọng tính từ lịch sử của bên mời thầu.
- **Benchmark phương pháp.** Đã chạy trên dữ liệu mở Paraguay DNCP 2025, bộ này có giá từng nhà thầu. Chia theo thời gian: 4.069 lượt huấn luyện, 798 lượt kiểm tra. Kết quả là AUC 0,554 và Brier 0,257, trong khi đoán theo tỉ lệ trúng chung cho Brier 0,247. **Kết quả này yếu**: mô hình xếp hạng chỉ nhỉnh hơn đoán bừa và xác suất chưa dùng được. Một nguyên nhân khả dĩ là Paraguay đấu giá ngược nhiều vòng, nên giá nộp đầu ít quyết định ai thắng. Nhóm báo riêng và không suy ra chất lượng cho Việt Nam.
- **Trạng thái ở Việt Nam.** Mới 3 gói có đủ giá của mọi nhà thầu (9 lượt). Mã nguồn từ chối huấn luyện khi dưới 30 gói đủ giá. Cho tới lúc đó, đường cong giá trong sản phẩm là giả định và được ghi rõ. Thu biên bản mở thầu là ưu tiên dữ liệu số 1.

### 4.3 Tối ưu danh mục có ràng buộc xác suất (chance-constrained CP-SAT)

- **Biến.** x(t,k) ∈ {0,1}: nộp gói t ở mức giá k. Mỗi gói chọn tối đa một mức giá. Ràng buộc `conflict_group` giữ nguyên như bản hiện có.
- **Kịch bản.** Sinh S kịch bản trúng/trượt bằng Monte Carlo có seed. Mỗi cặp (s, t) dùng một số ngẫu nhiên u(s,t) chung cho mọi mức giá. Gói trúng khi u(s,t) < P(win | t, k), nên giá thấp hơn luôn trúng ít nhất là ở những kịch bản mà giá cao hơn trúng.
- **Năng lực.** Với mỗi kịch bản s, doanh nghiệp, tuần và loại tài nguyên: nhu cầu của các gói trúng ≤ năng lực còn lại + dự phòng đã ký + M·z(s). Biến z(s) = 1 đánh dấu kịch bản vỡ năng lực.
- **Ràng buộc rủi ro (SAA).** Σ z(s) ≤ α·S, nghĩa là xác suất vỡ năng lực ước lượng không quá α.
- **Hàm mục tiêu.** Tối đa lãi kỳ vọng trên các kịch bản, trừ chi phí dùng liên danh hoặc thầu phụ dự phòng. Liên danh chỉ xét khi đã có consent và phân công phần việc. Tiền dùng số nguyên VND, biên lợi nhuận tính bằng basis point.
- **Kiểm định.**
  - Kiểm tra ngoài mẫu: đo lại tỉ lệ vỡ năng lực trên tập kịch bản mới sinh độc lập. Trong ca thử 7 gói, 200 kịch bản làm 18/40 seed vượt α = 5% khi kiểm lại; 1.000 kịch bản thì 0/15. Vì vậy mặc định là 1.000.
  - Test hồi quy: với P(win) = 1, bài toán cho lại đúng kết quả CP-SAT hiện tại (B+C, lãi 205 triệu VND).

### 4.4 Kế hoạch đánh giá

Các chỉ số dưới đây **chưa đo trên dữ liệu Việt Nam**. Mới có P(win) trên Paraguay (mục 4.2) và tỉ lệ vỡ năng lực ngoài mẫu trên dữ liệu giả định (mục 5.3). Phần mục tiêu là chỉ tiêu nhóm đặt ra, không phải kết quả.

| Thành phần | Chỉ số | Dữ liệu và cách chia | Baseline |
| --- | --- | --- | --- |
| Trích điều khoản | Precision, recall, F1; khớp chính xác ngưỡng và đơn vị; tỉ lệ sót điều khoản bắt buộc | 30 E-HSMT có nhãn (≥ 5 scan), chia train/dev/test theo **mã TBMT**; 2 người gắn nhãn chéo ≥ 10 hồ sơ, đo kappa | Parser regex hiện tại |
| Kiểm trích dẫn | Độ đúng trang; tỉ lệ chấp nhận nhầm khi cố ý dời trang hoặc đổi ngưỡng | Như trên, cộng ca nhiễu sinh tự động | Không kiểm trích dẫn |
| OCR | CER trên trang scan | Trang mẫu của HSMT TNH, có bản chép tay đối chiếu | Không OCR |
| Điều khoản hạn chế | Precision, recall | Trường `restrictive` trong nhãn, người đọc pháp lý duyệt | — |
| P(win) | AUC, Brier, đường hiệu chỉnh | Biên bản mở thầu, chia **theo thời gian** (huấn luyện trên các tháng cũ, kiểm tra trên các tháng mới nhất) và theo gói; Paraguay làm benchmark riêng | Tỉ lệ trúng cơ sở theo bên mời thầu |
| Danh mục | Lãi kỳ vọng, tỉ lệ vỡ năng lực ngoài mẫu ≤ α, thời gian giải | Fixture synthetic có seed; dữ liệu pilot khi có | Chỉ nộp bằng năng lực danh nghĩa |
| Hỏi đáp HSMT | Độ đúng câu trả lời | ViBidLQA (3.013 cặp; dựa trên NĐ 24/2024 đã bị thay thế, cần lọc) | — |

## 5. Thiết kế và kiến trúc

### 5.1 Luồng người dùng

Hộp thư cơ hội → đọc và xác minh HSMT (trang nguồn, cờ hạn chế) → đường cong giá → **màn "Rủi ro danh mục"** (lãi kỳ vọng, P(vỡ năng lực) theo tuần, phương án dự phòng) → Live Control (what-if, phiên bản, hoàn tác) → duyệt → xuất DOCX.

### 5.2 Kiến trúc

```
Web React / Expo  →  FastAPI (modular monolith, bidnexus_api)
                        ├─ ai/        đọc HSMT, OCR adapter, LLM, kiểm trích dẫn, P(win)
                        ├─ decision/  eligibility, năng lực tuần, dự toán, CP-SAT, liên danh, Shapley
                        ├─ contracts/ schema Pydantic dùng chung (VerifiedRequirement…)
                        └─ store      PostgreSQL (Compose) / SQLite (local)
Dịch vụ ngoài qua adapter:  SmartReader (OCR) · SmartBot / LLM · VNPT Cloud hoặc Modal
```

- AI chỉ tạo gợi ý. Quyết định đi qua rule engine và người duyệt.
- Mỗi quyết định truy lại được: phiên bản PDF, trang nguồn, điều khoản đã xác minh, snapshot đầu vào, kết quả, người duyệt.

### 5.3 Phần đã chạy

- **122 test backend đạt.** Nhóm chạy `pytest` ngày 23/12/2026. Các test bao phủ:
  - Ca hồi quy A/B/C: chọn B+C, lãi 205 triệu. Tăng chi phí B thêm 70 triệu thì đổi sang A+C, lãi 160 triệu. Ép chọn A+B thì không khả thi.
  - Ca liên danh X/Y/Z và Shapley 60/15/15.
  - Điều khoản `UNKNOWN` chặn quyết định.
  - Thiếu người theo tuần.
  - Ca đối tác rút.
  - Overbooking, kiểm trích dẫn, điều khoản hạn chế và chống rò rỉ của mô hình P(win).
- **Màn "Rủi ro danh mục" trên web local**, với 8 gói và đường cong giá **giả định**. Đội 12 người, α = 5%:

  | Cách chọn | Số gói nộp | Lãi kỳ vọng | P(thiếu người), đo ngoài mẫu |
  | --- | --- | --- | --- |
  | Chỉ nộp vừa sức | 4 | 72,4 triệu | 0% |
  | Overbooking | 6 | 92,8 triệu | 3,68% |
  | Overbooking, có 4 người dự phòng | 8 | 117,4 triệu | 3,4% |

- **Luồng PDF → DOCX trên web local:** tải PDF, xem trang nguồn, xác minh điều khoản, nhập lịch và định mức, tính danh mục, tạo phiên bản what-if, duyệt, xuất DOCX đúng snapshot đã duyệt (xem `docs/progress.md`).
- Có bản demo dữ liệu synthetic trên Modal và app Expo.

### 5.4 Phạm vi MVP Vòng 2

| Có trong MVP | Ngoài phạm vi |
| --- | --- |
| SmartReader OCR và LLM trích xuất có kiểm trích dẫn; bộ phát hiện điều khoản hạn chế | Tự động nộp hồ sơ lên cổng |
| P(win) và gợi ý giá; overbooking với liên danh dự phòng; màn Rủi ro danh mục | Quét tự động muasamcong |
| Đăng nhập và tenant cho demo public; SmartBot hỏi đáp có trích trang | Fine-tune mô hình lớn |

## 6. Khả thi và rủi ro

### 6.1 Dữ liệu: hiện có và cần thu

| Nhóm | Hiện có (23/12/2026) | Mục tiêu |
| --- | --- | --- |
| Kết quả thầu VN | 8 gói, 23 lượt (8 trúng / 15 trượt), HN · HCM · ĐN; 3 gói có đủ giá mọi nhà thầu | 300 gói, 24 tháng, 2–3 tỉnh |
| E-HSMT | 32 mã TBMT đầu mối, đã tải 4; thêm 1 HSMT TNH 61 trang scan; 19 nhãn nháp chưa duyệt chéo | 30 hồ sơ có nhãn, ≥ 5 scan |
| Doanh nghiệp | 3 đầu mối, chưa liên hệ, chưa có thỏa thuận | 2–3 doanh nghiệp đồng ý |
| Pháp lý, benchmark | Luật 22/2023, NĐ 214/2025, TT 79/2025, TT 168/2026; ViBidLQA; BidCorpus; Paraguay DNCP | Đủ |

### 6.2 Pháp lý và tuân thủ

- **Dữ liệu cá nhân:** tuân theo Nghị định 13/2023/NĐ-CP. Dữ liệu doanh nghiệp chỉ lấy khi có đồng ý, được ẩn danh, bản gốc để ngoài Git và giới hạn quyền truy cập.
- **Không quét hàng loạt** Hệ thống mạng đấu thầu quốc gia. Dữ liệu được mở và tải theo từng gói hoặc qua nguồn có giấy phép, có link nguồn cho từng dòng.
- **Con người trong vòng lặp:** AI chỉ gợi ý. Điều khoản bắt buộc phải được người dùng xác minh. Danh mục phải được duyệt theo phiên bản trước khi xuất.
- **Chống thông thầu** (Luật Đấu thầu Điều 16 khoản 3):
  - Không bao giờ chia sẻ giá dự kiến hay ý định nộp giữa các nhà thầu cạnh tranh.
  - P(win) chỉ học từ kết quả công khai trong quá khứ.
  - Liên danh chỉ lập giữa các bên đã đồng ý, cho đúng phần việc đã khai.
  - Giá và bí mật của từng khách hàng được tách riêng theo tenant.
- **Phí theo kết quả** cần ý kiến pháp lý trước khi áp dụng.

### 6.3 Rủi ro chính

| Rủi ro | Giảm thiểu |
| --- | --- |
| Không thu kịp 300 biên bản mở thầu | Benchmark phương pháp trên Paraguay; báo khoảng tin cậy; overbooking vẫn chạy với P(win) do người dùng nhập |
| LLM trích sai hoặc bịa | Kiểm trích dẫn đúng trang, không khớp thì loại; người xác minh |
| Chưa có quyền dùng SmartReader/SmartBot | Adapter qua biến môi trường; vẫn có parser văn bản và lối thoát `NEEDS_OCR` |
| P(win) lệch khi thị trường đổi | Hiệu chỉnh theo thời gian; α do người dùng chọn; luôn có phương án dự phòng |
| Giả thuyết người dùng sai | Phỏng vấn với tiêu chí bác bỏ (mục 1.4) trước khi chốt mô hình kinh doanh |

## 7. Đội ngũ

| Vai trò | Workspace | Trách nhiệm |
| --- | --- | --- |
| Thành viên 1 · AI | `ai/` | SmartReader/LLM, kiểm trích dẫn, bộ phát hiện điều khoản hạn chế, P(win), bộ đánh giá |
| Thành viên 2 · Decision | `decision/` | Overbooking chance-constrained CP-SAT, năng lực tuần, dự toán, liên danh, Shapley |
| Thành viên 3 · Product | `product/` | API, web, mobile, triển khai, bảo mật, demo end-to-end |
| Kinh tế / BA | `data/market/`, `docs/` | Phỏng vấn, thu dữ liệu, TAM-SAM-SOM, mô hình kinh doanh, proposal song ngữ |

Schema dùng chung nằm ở `contracts/`. Mọi thay đổi schema cần cả ba thành viên kỹ thuật duyệt.

## 8. Lộ trình

| Mốc | Bàn giao |
| --- | --- |
| **26/12/2026 · Nộp Vòng 1** | Proposal song ngữ; bản đầu overbooking trên fixture; thiết kế pipeline SmartReader → LLM → kiểm trang; 3 phỏng vấn |
| 29/12/2026 · Top 20 | Thu biên bản mở thầu và E-HSMT, gắn nhãn ≥ 10 hồ sơ |
| **02/01/2027 · Nộp Vòng 2** | Tích hợp SmartReader và LLM; số đo recall và độ đúng trang; P(win) có AUC/Brier trên tập giữ riêng; overbooking và gợi ý giá trong API; màn Rủi ro danh mục; demo public có đăng nhập; video demo |
| 04/01/2027 · Top 5 | Phân tích lỗi, giới hạn mô hình, kịch bản demo 4 phút |
| **07/01/2027 · Chung kết** | Trình bày 10 phút và Q&A 5 phút; giải thích thuật toán bằng ví dụ đội 12 người |

## Nguồn

1. Thể lệ VNPT AI Hackathon 2026: https://vnptai.io/sovereign-intelligence-now
2. Thống kê đấu thầu qua mạng 2025, Thanh Niên: https://thanhnien.vn/nam-2025-gan-100-goi-thau-trien-khai-qua-he-thong-dau-thau-qua-mang-quoc-gia-18525122909584617.htm
3. Số nhà thầu bình quân mỗi gói, Vietstock/Investing: https://vn.investing.com/news/economy-news/nhung-con-so-an-tuong-cua-dau-thau-qua-mang-trong-6-thang-dau-nam-2026-2717414
4. DauThau.info ứng dụng AI phân loại gói thầu: https://dauthau.asia/news/tin-tuc/dauthau-info-thanh-cong-ung-dung-ai-de-phan-loai-goi-thau-theo-linh-vuc-nganh-nghe-1597.html
5. DauThau.info gói VIP3: https://dauthau.asia/news/tin-tuc/gioi-thieu-goi-vip3-1434.html
6. So sánh công cụ AI cho hồ sơ thầu 2026, TenderRender: https://www.tenderrender.com/en-us/blog/best-ai-bid-management-software
7. Mở thầu qua mạng công khai giá dự thầu: https://huongdandauthau.com/huong-dan-dau-thau/cho-nguoi-moi-bat-dau/mo-thau-qua-mang-la-gi-172.html
8. Luật Đấu thầu 22/2023/QH15 (Điều 16, Điều 44); Nghị định 214/2025/NĐ-CP; Thông tư 79/2025/TT-BTC; Thông tư 168/2026/TT-BTC. Bản tải và SHA-256 nằm ở `data/external/MANIFEST.json`.
