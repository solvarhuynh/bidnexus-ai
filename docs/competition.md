# Chiến lược dự thi · Đề 06 Bidding

Cập nhật 23/12/2026. Nguồn thể lệ: [vnptai.io/sovereign-intelligence-now](https://vnptai.io/sovereign-intelligence-now).

## 1. Thể lệ cần nhớ

| Mốc Track 1 | Ngày |
| --- | --- |
| Đóng đăng ký và nộp Vòng 1 (proposal docx/slide, **song ngữ Việt–Anh**, video tùy chọn) | **26/12/2026** |
| Top 20 | 29/12/2026 |
| Đóng Vòng 2 (MVP demo + tài liệu song ngữ) | 02/01/2027 |
| Top 5 → Chung kết (10 phút trình bày + 5 phút Q&A) | 04/01 → 07/01/2027 |

Đề 06 yêu cầu: AI giúp doanh nghiệp **tiếp cận nhiều cơ hội đấu thầu hơn và tăng khả năng thắng thầu, mà không cần tăng nguồn lực tương ứng**.

**Vòng 1** (100 điểm, cần ≥ 70 để vào Top 20):

| Nhóm tiêu chí | Điểm | Chi tiết |
| --- | --- | --- |
| Phù hợp | 20 | Gồm 10 điểm phân tích và xác thực vấn đề |
| Giá trị | 15 | Gồm TAM-SAM-SOM |
| Đổi mới | 15 | Phải chứng minh **không có sản phẩm tương tự hoặc khác ≥ 30% tính năng cốt lõi** |
| **Phương pháp AI** | **25** | Phương pháp và công nghệ chiếm 15 |
| Kiến trúc | 15 | |
| Khả thi và rủi ro | 10 | |

**Vòng 2** (100 điểm):

| Nhóm tiêu chí | Điểm |
| --- | --- |
| AI | 25 |
| **MVP** | **30** |
| Triển khai | 20 (tiêu chí phân định khi hòa) |
| Thị trường | 25 (mô hình kinh doanh 10, thương mại hóa 10) |

Điểm chung cuộc gồm 80% Vòng 2 và 20% chung kết.

Thể lệ khuyến khích dùng hệ sinh thái VNPT AI, như SmartReader (OCR, bóc tách, tóm tắt) và SmartBot (hỏi đáp LLM trên tài liệu). Đội vẫn được dùng thêm AI bên ngoài.

## 2. Vì sao đề tài hiện tại thấy "dở"

Kỹ thuật không dở: 69 test đạt và luồng PDF → DOCX chạy thật. Vấn đề nằm ở **câu chuyện** và **phần AI**.

1. **Giả định sai từ gốc.** CP-SAT hiện tối ưu với giả định *trúng mọi gói đã chọn*. Thực tế mỗi gói có trung bình 2,78 nhà thầu (2025), nên một gói được chọn chỉ trúng khoảng 30–40%. Câu "nếu trúng hết thì có làm nổi không" là câu hỏi mà nhà thầu ít khi gặp.
2. **Phần AI mỏng.** Repo đọc PDF bằng regex và từ khóa, chưa gọi SmartReader, SmartBot hay LLM nào, và chưa có số đo. Trong khi đó phần AI chiếm 25 điểm ở cả hai vòng.
3. **Đổi mới chưa chứng minh được.**
   - DauThau.info đã có săn tin, phân tích đối thủ và biểu đồ giá trúng so với giá gói.
   - Lucius và AutogenAI đã có bid/no-bid và trích điều khoản.
   - Proposal hiện tại khó chứng minh "khác ≥ 30%".
4. **Chưa trả lời trực tiếp đề bài.** Đề bài nói "nhiều cơ hội hơn, thắng nhiều hơn, không thêm người". Repo trả lời "chọn ít gói cho an toàn", tức là gần như ngược hướng.

## 3. Hướng mới: nhà thầu cũng cần "overbooking" như hãng bay

> **Bài toán thật của SME:** nộp ít thì nhân sự ngồi chơi. Nộp nhiều thì có tuần trúng dồn dập, thiếu người, phải bỏ thầu (mất bảo đảm dự thầu) hoặc làm ẩu rồi bị phạt. Hiện chưa công cụ nào trả lời câu **"tuần này nên nộp những gói nào, giá bao nhiêu, để kỳ vọng lãi cao nhất mà xác suất vỡ năng lực dưới 5%?"**

Hãng bay bán vé vượt số ghế vì biết có tỉ lệ khách không đến. Nhà thầu cũng có thể nộp vượt năng lực vì biết tỉ lệ trúng. Điều kiện là **đo được xác suất trúng** và **có phương án dự phòng** khi trúng nhiều.

Ví dụ minh họa:
- Mỗi gói cần 4 người, lãi 60 triệu, xác suất trúng 30%. Đội có 12 người.
- Tư duy cũ chỉ nộp 3 gói, kỳ vọng lãi 54 triệu.
- Nộp 6 gói: kỳ vọng lãi 108 triệu (gấp đôi), xác suất cần hơn 12 người là 7%.
- Nộp 5 gói: kỳ vọng lãi 90 triệu, xác suất vỡ năng lực 3%.
- Nếu đã ký trước liên danh hoặc thầu phụ dự phòng cho phần vượt, rủi ro 3% đó cũng có chỗ đỡ.

Câu chuyện này trả lời thẳng đề bài: **nhiều cơ hội hơn, nhiều hợp đồng hơn, không tăng người.**

### Ba trụ cột, dựa trên phần đã có

| Trụ cột | Làm gì | Dựa trên mã sẵn có | Người phụ trách |
| --- | --- | --- | --- |
| **① Đọc HSMT có trích nguồn** | SmartReader OCR → LLM trích điều khoản thành `VerifiedRequirement`. Đoạn trích phải khớp đúng trang, nếu không thì giữ `UNKNOWN`. Gắn cờ điều khoản **hạn chế cạnh tranh** (Luật Đấu thầu 2023, Điều 44 khoản 3) và soạn nháp đề nghị làm rõ. SmartBot hỏi đáp trên HSMT | Pipeline PDF, kho phiên bản, xác minh, chặn `UNKNOWN` | AI |
| **② Xác suất trúng theo giá** | Học `P(win \| tỉ lệ giá/giá gói, số đối thủ, bên mời thầu, tỉnh)` từ **biên bản mở thầu công khai**. Biên bản này liệt kê giá của mọi nhà thầu. Kết quả là đường cong xác suất trúng theo mức giá và mức giá gợi ý | Giá sàn theo dự toán đã có, làm cận dưới cho giá | AI |
| **③ Danh mục có xác suất (overbooking)** | Monte Carlo các kịch bản trúng/trượt, rồi CP-SAT chọn (gói, mức giá) để tối đa lãi kỳ vọng với ràng buộc P(vỡ năng lực theo tuần) ≤ α. Phần vượt được chuyển cho liên danh hoặc thầu phụ dự phòng có consent | CP-SAT theo `công_ty:tuần:tài_nguyên`, `conflict_group`, liên danh, Shapley, simulation có seed | Decision |

Khung Live Control, phiên bản, duyệt và DOCX giữ nguyên. Đó là phần "sẵn sàng triển khai" mà giám khảo chấm 20 điểm.

### Khác biệt có thể chứng minh

| Năng lực cốt lõi | DauThau.info | Lucius / AutogenAI / Altura | **BidNexus** |
| --- | --- | --- | --- |
| Săn tin, phân loại gói | Có (AI phân loại khoảng 85–90%) | Có | Dùng lại nguồn công khai |
| Thống kê giá đối thủ | Có (biểu đồ, so 29 tiêu chí) | Một phần | Có |
| Trích điều khoản có trang nguồn, chặn khi thiếu căn cứ | Không thấy | Có (tiếng Anh, EU/US) | **Có, tiếng Việt, theo webform TT 79/2025** |
| Phát hiện điều khoản hạn chế cạnh tranh, nháp kiến nghị | Không thấy | Không | **Có** |
| Xác suất trúng theo **từng mức giá** | Không (chỉ gợi ý cách tự ước lượng) | Không công bố số liệu | **Có** |
| **Chọn danh mục nhiều gói theo năng lực theo tuần** | Không | Không (đánh giá từng gói) | **Có** |
| **Overbooking + liên danh dự phòng** | Không | Không | **Có** |

Bốn trên bảy năng lực cốt lõi chưa thấy ở đối thủ, vượt ngưỡng "khác ≥ 30%". Cần chụp màn hình hoặc tài liệu đối thủ làm bằng chứng trong proposal.

### Thị trường và mô hình kinh doanh (BA hoàn thiện)

- **TAM:** 220.360 nhà thầu đăng ký trên hệ thống (2025). Năm 2025 có 106.113 gói qua mạng, giá trị khoảng 1,2 triệu tỷ đồng.
- **SAM:** nhà thầu dịch vụ phi tư vấn thâm dụng lao động, gồm vệ sinh, bảo vệ, cây xanh, vận hành tòa nhà.
- **SOM:** cần lấy số doanh nghiệp theo VSIC 8121/8129 có tham dự thầu, rồi ước tỉ lệ chuyển đổi.
- **Kênh bán (lợi thế riêng khi thi VNPT):** mọi nhà thầu đấu thầu qua mạng đều cần chữ ký số. Có thể bán kèm VNPT-CA, VNPT Invoice và hạ tầng VNPT Cloud.
- **Gói giá:**
  - Freemium: đọc 3 HSMT mỗi tháng.
  - Pro: thuê bao theo số gói phân tích mỗi tháng.
  - Phí theo kết quả: % nhỏ trên hợp đồng trúng nhờ gợi ý. Cần thận trọng về pháp lý.
- **Tác động đo được:**
  - Số gói nộp mỗi tháng với cùng đội ngũ.
  - Tỉ lệ trúng.
  - Số tuần vỡ năng lực.
  - Thời gian đọc một HSMT.

## 4. Dữ liệu nên thu (chi tiết trong [data/](../data/README.md))

| Ưu tiên | Dữ liệu | Dùng cho | Khối lượng tối thiểu |
| --- | --- | --- | --- |
| 1 | Biên bản mở thầu + KQLCNT gói dịch vụ phi tư vấn (giá từng nhà thầu, giá gói, ai trúng) | Mô hình P(win), số liệu thị trường | 300 gói, 24 tháng, 2–3 tỉnh |
| 2 | E-HSMT PDF + webform tiêu chí, có nhãn điều khoản theo trang | Đo recall và độ đúng trang nguồn, so LLM với regex | 30 hồ sơ (≥ 5 scan) |
| 3 | 2–3 doanh nghiệp thật hoặc ẩn danh: năng lực theo tuần, định mức, lịch sử nộp/trúng | Hiệu chỉnh mô phỏng, ca demo thật | 2 doanh nghiệp |
| 4 | 5–8 phỏng vấn người làm thầu | Xác thực vấn đề (10 điểm V1), mức sẵn sàng trả | 5 cuộc |

Về pháp lý: thu thủ công hoặc qua nguồn có giấy phép, ghi link nguồn cho từng dòng, ẩn danh theo Nghị định 13/2023. Đã có thông tin cổng cấm quét tự động; cần kiểm lại điều khoản hiện hành.

## 5. Kế hoạch theo mốc

| Đến | AI (`ai/`) | Decision (`decision/`) | Product (`product/`) | BA |
| --- | --- | --- | --- | --- |
| **26/12 · Vòng 1** | Thiết kế pipeline SmartReader → LLM → kiểm trang. Thử nghiệm P(win) trên 50–100 gói thu tay | Bản đầu overbooking SAA trên fixture, ra bảng như §3 | Ảnh giao diện mới (mockup hộp thư cơ hội, màn rủi ro) | Proposal song ngữ, bảng đối thủ, TAM-SAM-SOM, 3 phỏng vấn |
| **02/01 · Vòng 2** | Tích hợp SmartReader + LLM. Bộ đo recall và độ đúng trang. Mô hình P(win) có AUC/Brier trên tập giữ riêng | Overbooking + mức giá + liên danh dự phòng trong API, test hồi quy với P(win)=1 | Demo public có đăng nhập và tenant, màn rủi ro, SmartBot, p95 tính lại | Mô hình kinh doanh, kênh VNPT-CA, video demo |
| **07/01 · Chung kết** | Phân tích lỗi, giới hạn mô hình | Giải thích thuật toán bằng ví dụ 12 người | Kịch bản demo 4 phút ổn định | Bảo vệ đề xuất kinh doanh |

## Nguồn

- [Thể lệ VNPT AI Hackathon](https://vnptai.io/sovereign-intelligence-now)
- [Thống kê đấu thầu qua mạng 2025 – Thanh Niên](https://thanhnien.vn/nam-2025-gan-100-goi-thau-trien-khai-qua-he-thong-dau-thau-qua-mang-quoc-gia-18525122909584617.htm)
- [Số nhà thầu bình quân mỗi gói 2024–2025 – Vietstock/Investing](https://vn.investing.com/news/economy-news/nhung-con-so-an-tuong-cua-dau-thau-qua-mang-trong-6-thang-dau-nam-2026-2717414)
- [DauThau.info: AI phân loại gói thầu](https://dauthau.asia/news/tin-tuc/dauthau-info-thanh-cong-ung-dung-ai-de-phan-loai-goi-thau-theo-linh-vuc-nganh-nghe-1597.html)
- [DauThau.info: gói VIP3 phân tích đối thủ](https://dauthau.asia/news/tin-tuc/gioi-thieu-goi-vip3-1434.html)
- [So sánh công cụ AI cho hồ sơ thầu 2026 – TenderRender](https://www.tenderrender.com/en-us/blog/best-ai-bid-management-software)
- [Điều kiện hạn chế nhà thầu trong HSMT – Thư viện Pháp luật](https://thuvienphapluat.vn/phap-luat/co-duoc-neu-dieu-kien-trong-ho-so-moi-thau-nham-han-che-su-tham-gia-cua-cac-nha-thau-hay-khong-214394-161225.html)
- [Thông tư 79/2025/TT-BTC thay Thông tư 22/2024 – DauThau](https://dauthau.asia/news/dau-thau/diem-moi-cua-thong-tu-79-2025-tt-btc-1660.html)
- [Nghị định 214/2025/NĐ-CP thay Nghị định 24/2024](https://thuvienphapluat.vn/phap-luat-nha-dat/nghi-dinh-2142025ndcp-thay-the-nghi-dinh-242024ndcp-huong-dan-luat-dau-thau-ve-lua-chon-nha-thau-ba-10927.html)
- [Biên bản mở thầu qua mạng công khai giá dự thầu](https://huongdandauthau.com/huong-dan-dau-thau/cho-nguoi-moi-bat-dau/mo-thau-qua-mang-la-gi-172.html)
