# Báo cáo đối chiếu BidTwin AI và BidNexus AI

**Phạm vi.** Đọc nội dung và hình minh họa của bản ý tưởng BidTwin AI và proposal BidNexus AI, đối chiếu với mã nguồn tại commit `08dc78b` và chạy lại các ca tính trên fixture local. Các ví dụ trong hai tài liệu và các lần tính trong báo cáo dùng dữ liệu giả định. Những tiêu chí cuộc thi được dẫn theo hai tài liệu. [Bản ý tưởng](chỉ%20là%20ý%20tưởng.docx) · [Proposal](BidNexus-AI-Proposal-VN.docx) · [Trạng thái repo](bidnexus-ai/docs/PROGRESS.md)

## 1. Kết luận

**Proposal vẫn đúng Đề 06, nhưng phần trình diễn đã đổi trọng tâm.** BidTwin AI đặt câu hỏi liệu nhà thầu có thể phục vụ đúng yêu cầu và có lãi sau khi trúng nhiều gói cùng lúc. BidNexus AI giữ câu hỏi này, thêm câu hỏi nên dự cùng ai và mở rộng phạm vi với liên danh, Shapley, tình huống đối tác rút, Live Control, duyệt và hoàn tác. Trong khi đó, demo năng lực của bản ý tưởng mô tả khối lượng, nguồn nhân sự, thiết bị và mô phỏng hợp đồng riêng. Proposal vẫn giữ mô hình này trong kiến trúc nhưng minh họa cụ thể hơn cho nhánh liên danh. [Ý tưởng §1–5](chỉ%20là%20ý%20tưởng.docx) · [Proposal §1–4, §6–7](BidNexus-AI-Proposal-VN.docx)

**Repo hiện có các bộ tính chạy thật, nhưng còn thiếu luồng nối từ hồ sơ đến quyết định.** Hệ thống tìm đoạn và trang trong PDF tải lên. Khi chọn danh mục, API nạp fixture A/B/C và đánh dấu các gói `PASS`. Khi ghép liên danh, API lấy ngưỡng của gói D từ fixture, rồi gắn tham chiếu tới PDF mẫu. Việc sửa điều kiện ở hồ sơ người dùng chưa thể thay đổi kết quả tối ưu. Đồng thời, mô phỏng chạy sau khi bộ giải đã chọn danh mục nên kết quả SLA và chi phí mô phỏng chưa tham gia quyết định chọn gói. [API tài liệu](bidnexus-ai/backend/full-stack/src/bidnexus/api/documents.py) · [API tính lại](bidnexus-ai/backend/full-stack/src/bidnexus/api/demo.py) · [Điều phối quyết định](bidnexus-ai/backend/full-stack/src/bidnexus/demo_decisions.py)

## 2. Ý tưởng gốc, proposal và repo hiện tại

| Năng lực | BidTwin AI và BidNexus AI | Kết quả rà repo |
| --- | --- | --- |
| Sàng lọc nhiều cơ hội | Ý tưởng §1, §3.3 đặt mục tiêu tăng số hồ sơ xử lý với cùng đội ngũ và đo thời gian sàng lọc. Proposal §1.3 và §8 tiếp tục mục tiêu, bổ sung 8 mã thông báo ở §9.1 làm đầu mối. | Màn hình đọc từng PDF và danh mục mẫu hoạt động. Chưa có luồng nhập nhiều hồ sơ vào cùng danh mục, trạng thái sàng lọc theo gói hay đo số cơ hội xử lý trên mỗi giờ. Tích hợp tìm gói tự động chưa phải yêu cầu MVP rõ trong hai bản. |
| Đọc PDF, scan và dẫn nguồn | Ý tưởng §4.1 yêu cầu PDF/scan, SmartReader và trường dữ liệu có trang nguồn. Proposal §5 bổ sung PhoBERT, truy xuất hybrid, reranker, SmartBot và bộ đo. | Đọc PDF có text, tách đoạn, lưu thông tin trang và báo cần OCR. Baseline hiện tại là giao từ khóa và gợi ý theo mẫu. Chưa tích hợp OCR SmartReader, SmartBot hay benchmark trên hồ sơ được cấp quyền. |
| Xác minh và đối chiếu điều kiện | Cả hai bản muốn xem tiêu chí bắt buộc, bằng chứng và trạng thái đạt, chưa đạt, chưa xác định. Proposal §5.2 mô tả chuyển điều kiện đã xác minh sang rule engine. | Có kiểu dữ liệu và rule engine cho liên danh, gồm điều kiện cộng gộp, theo thành viên và theo phần việc. Chưa có luồng xác minh điều kiện của PDF tải lên rồi dùng lại điều kiện đó cho quyết định dự độc lập hoặc liên danh. |
| Năng lực doanh nghiệp theo thời gian | Ý tưởng §2, §4, §5 xem bảng nhân sự, thiết bị, chi phí và khối lượng là đầu vào nghiệp vụ. Proposal §2 và Hình 6 giữ lịch theo tuần, hợp đồng hiện hữu và ca thiếu 7 người. | Có model, fixture và bảng đọc năng lực mẫu. Chưa nhập bảng nguồn lực, khai hợp đồng đang chiếm người hoặc thiết bị và tính công suất còn lại theo tuần qua luồng sản phẩm. Slider tổng chỉ điều chỉnh giả định demo. |
| Mô hình chi phí và mức dịch vụ | Ý tưởng §4–5 yêu cầu tính lại chi phí, mức đáp ứng và biên lợi nhuận khi thay đổi khối lượng hoặc nhân sự. Proposal §2 và §5 giữ mô hình, §7 nhấn vào stress test và đối tác rút. | Có mô phỏng công suất, giờ, thiếu hụt, cờ SLA và khoảng biến động chi phí. Demo đặt chi phí đơn vị công việc bằng 0 và tính mô phỏng sau tối ưu. Chưa có bảng định mức lao động, vật tư, thiết bị, thay ca hay mô hình chất lượng được đối chiếu với một hợp đồng vệ sinh. |
| Giá sàn và tối ưu đa gói | Ý tưởng §3 và proposal §3 giữ giá sàn theo biên lợi nhuận và lựa chọn nhiều gói chung tài nguyên. Proposal xác định rõ công thức `chi phí / (1 − biên lợi nhuận tối thiểu)`. | CP-SAT, giá sàn nội bộ, giới hạn người, thiết bị, ngân sách và lý do không khả thi đã chạy. Dữ liệu dùng để chọn gói là A/B/C mẫu. Chưa dùng dự toán vận hành theo hồ sơ thật để tính giá sàn và lợi nhuận. |
| Liên danh, Fair Share, đối tác rút | Đây là phần mới của proposal §3–4. Liên danh có giá trị khi xử lý thiếu năng lực cụ thể và kiểm tra lại điều kiện. Shapley hỗ trợ giải thích đóng góp. | Có ghép X+Y/X+Z, loại Y+Z, ca Y rút, kiểm consent và phạm vi rule ở tầng thuật toán. Giá trị của mỗi tổ hợp đạt trong demo đều lấy từ cùng số lợi nhuận giả định 90 triệu. Chưa có phân công thực tế, dự toán riêng theo tổ hợp hay luồng kết nối gói D đã đủ điều kiện với cùng bài toán chọn danh mục. |
| Điều khiển kịch bản | Ý tưởng §5 nhấn vào thay giả định rồi xem quyết định đổi. Proposal §4.2 bổ sung khóa/ép, so trước–sau, duyệt, hoàn tác và audit. | Có thông số, nút tính lại, so sánh, trạng thái và lịch sử trong phiên. Chưa lưu phiên bản, người duyệt, nhật ký nghiệp vụ hoặc hoàn tác có lịch sử. Nút đặt lại chỉ trả thông số về mặc định. |
| Phương án để người quản lý sử dụng | Ý tưởng §4.1 và mockup bước 5 đã yêu cầu ma trận tuân thủ, dự toán, kế hoạch nhân sự/thiết bị, giả định, trang nguồn, duyệt và xuất DOCX/XLSX. Proposal §7.7 giữ và thêm phần việc liên danh, nhật ký. | Giao diện đang xem trước kết quả tính. Chưa tạo bộ phương án gồm checklist có nguồn, dự toán chi tiết, lịch triển khai và DOCX/XLSX gắn với một phiên bản đã duyệt. |
| Chứng minh hiệu quả với người dùng | Ý tưởng §3.3 và §7 muốn đo thời gian, bỏ sót điều kiện, số phương án khả thi và ROI. Proposal §8–10 có kế hoạch khảo sát, split và benchmark. | Có bằng chứng test kỹ thuật và nghiệm thu synthetic. Chưa thấy số đo tiết kiệm giờ công, recall điều khoản và độ đúng trích dẫn trên HSMT được cấp quyền, chi phí/hồ sơ hay kết quả pilot trong repo. |

Nguồn triển khai theo nhóm: [Đọc PDF](bidnexus-ai/backend/ai/src/bidnexus_ai/documents.py) · [Luật liên danh](bidnexus-ai/backend/decision-engine/src/bidnexus_decision/consortium.py) · [Tối ưu và giá sàn](bidnexus-ai/backend/decision-engine/src/bidnexus_decision/portfolio.py) · [Mô phỏng](bidnexus-ai/backend/decision-engine/src/bidnexus_decision/simulation.py) · [Điều khiển kịch bản](bidnexus-ai/frontend/web/src/app/Portfolio.tsx) · [Hồ sơ năng lực và báo cáo](bidnexus-ai/frontend/web/src/app/DecisionViews.tsx)

## 3. Các ca chạy lại cho thấy khoảng trống ở đâu

| Ca local | Kết quả quan sát | Cách đọc |
| --- | --- | --- |
| A/B/C, cơ sở 12 người | Chọn B+C, lãi 205 triệu đồng. | Bộ giải chọn danh mục thật theo fixture. |
| Chi phí gói B tăng 70 triệu | Chọn A+C, lãi 160 triệu đồng. | Chi phí nhập tay tham gia mục tiêu tối ưu. |
| Ép chọn A+B | `INFEASIBLE`, với 14 người cần và 12 người khả dụng theo fixture. | Bộ giải giữ giới hạn nguồn lực. |
| Y rút khỏi liên danh | Gói D chuyển từ X+Y sang X+Z, còn danh mục A/B/C vẫn là B+C, lãi 205 triệu. | Kết quả phù hợp với cách demo tách gói D. Ca này chứng minh ghép lại liên danh, chưa chứng minh ảnh hưởng của liên danh lên danh mục chung. |
| Cô lập gói B bằng ngân sách 400 triệu, ép B, cho đủ người và thiết bị, rồi tăng khối lượng 25% | Khối lượng mô phỏng 240 → 300 đơn vị, nhu cầu 6 → 8 người và 2 → 3 thiết bị. Chi phí dùng để tối ưu vẫn 315 triệu, lợi nhuận vẫn 135 triệu, trung vị chi phí mô phỏng vẫn 316.039.500 đồng. | Tỷ lệ khối lượng đổi nhu cầu nguồn lực, nhưng cấu hình demo chưa quy đổi phần tăng thành tiền. Chênh lệch giữa chi phí mô phỏng và chi phí tối ưu cũng chưa phản hồi ngược vào giá sàn hay quyết định. |

File dữ liệu sinh có 20 doanh nghiệp và 8 gói. API đọc số lượng để hiển thị thông tin bộ dữ liệu. Các ca tính thực tế ở trên dùng fixture A/B/C và X/Y/Z–D riêng. [Dữ liệu repo](bidnexus-ai/data/README.md) · [Nạp dữ liệu](bidnexus-ai/backend/full-stack/src/bidnexus/demo_data.py) · [Lệnh tính theo fixture](bidnexus-ai/backend/full-stack/src/bidnexus/demo_decisions.py)

## 4. Nên chỉnh lại đề tài thế nào

**Câu định vị đề xuất.** *BidNexus AI giúp nhà thầu dịch vụ vệ sinh sàng lọc nhiều hồ sơ với cùng đội ngũ, chuyển điều kiện có bằng chứng thành kế hoạch nguồn lực và giá sàn, rồi chọn danh mục thực hiện được và có lãi. Khi thiếu năng lực, hệ thống kiểm tra liên danh phù hợp và tính lại phương án.*

**Luồng đề xuất cho một demo xuyên suốt.**

1. **Gắn hồ sơ vào gói.** Dùng một HSMT được cấp quyền hoặc mẫu ghi rõ giả lập. Trích vài điều kiện có tác động đến quyết định, chẳng hạn nhân sự theo ca, hợp đồng tương tự và thời hạn bố trí người thay. Hiển thị ngưỡng, đơn vị, phạm vi áp dụng và trang để người dùng xác minh.
2. **Nhập năng lực và dự toán.** Dùng bảng nhỏ theo tuần gồm người, thiết bị, phần đã phân cho hợp đồng hiện hữu và chi phí. Với gói vệ sinh, có thể bắt đầu bằng khối lượng công việc, năng suất, công lao động, vật tư và thiết bị. Ghi nguồn hoặc nhãn giả định cho từng định mức.
3. **Chạy một đường quyết định duy nhất.** Điều kiện bắt buộc thiếu bằng chứng chuyển sang chờ xác minh. Nếu có thiếu hụt đã xác định, thử nhánh liên danh khi hồ sơ cho phép. Lấy dự toán từ mô phỏng làm chi phí đưa vào giá sàn và CP-SAT. Chọn cách xử lý SLA theo nghiệp vụ, chẳng hạn điều kiện cứng khi HSMT quy định bắt buộc và cảnh báo có giải thích cho các chỉ báo rủi ro còn lại.
4. **Cho giám khảo thay một đầu vào có hậu quả.** Duyệt một thay đổi ở điều khoản hoặc sửa sản lượng, định mức hay lịch đã chiếm. Chỉ ra từ trang hồ sơ đến biến hoặc ràng buộc nào đổi, gói nào bị loại và vì sao giá sàn hoặc danh mục đổi. Giữ A/B/C và Y rút làm ca kiểm hồi quy.
5. **Kết thúc bằng phương án quản lý có thể dùng.** Gom cùng một phiên bản ma trận điều kiện, dự toán, lịch, lý do chọn/bỏ, rủi ro và liên kết trang nguồn. Chọn một định dạng xuất đầu tiên phù hợp với giám khảo hoặc người duyệt. Proposal hiện cam kết cả DOCX và XLSX, nên cần ghi rõ nếu thu hẹp phạm vi bản trình diễn.

**Thứ tự ưu tiên.**

| Ưu tiên | Bàn giao nên làm trước | Điều kiện để coi là đã nối luồng |
| --- | --- | --- |
| 1. Hồ sơ → quyết định | AI/ML ra điều kiện có trang nguồn. Full-stack cho người dùng xác minh và nối vào engine. | Đổi ngưỡng đã xác minh của đúng hồ sơ làm thay đổi kết quả đối chiếu của chính gói đó. Bản mới và trang nguồn truy lại được. |
| 2. Vận hành → giá sàn → danh mục | BA chốt định mức và giả định cho một hợp đồng. Optimization đưa chi phí tính được và điều kiện nguồn lực vào bài toán chọn gói. | Giữ nguyên doanh thu, tăng điều kiện vận hành có chi phí; dự toán và giá sàn phải đổi theo mô hình. Chiếu được thay đổi từ bảng đầu vào đến kết quả. |
| 3. Đầu ra và minh chứng | Full-stack tạo bản phương án và mốc duyệt. BA và AI/ML đo sàng lọc thủ công so với có trợ lý trên cùng tập được phép. | Người duyệt mở đúng trang, đọc được bảng chi phí và thấy lý do chọn/bỏ. Báo số hồ sơ, phương pháp và lỗi còn lại cùng số đo. |
| 4. Nhánh liên danh và mở rộng | Chạy một ca thiếu điều kiện, kiểm tra quyền và tính lại khi đối tác rút. Mở rộng Fair Share, OCR/truy xuất và benchmark theo dữ liệu và quyền sẵn có. | Nếu đưa gói liên danh vào danh mục, ca đối tác rút phải đánh giá lại gói đó và danh mục. Chỉ mở rộng mô hình khi có bộ nhãn và phép đo rõ. |

Camera AI, robot, SimPy chi tiết, dự báo xác suất trúng và ERP đều đã nằm ở phần mở rộng trong proposal. Chưa thấy các tính năng này cần để chứng minh luồng lõi. Với AI/ML, phép kiểm có giá trị trước fine-tuning là phân biệt **tìm đúng trang, trích đúng ngưỡng và biết dừng khi thiếu căn cứ**. Với nhóm kinh tế, phần có giá trị nhất là một dự toán và bộ định mức được người làm vận hành xác nhận, đi kèm số đo thời gian sàng lọc thực tế. [Proposal §5–6, §8–9](BidNexus-AI-Proposal-VN.docx)
