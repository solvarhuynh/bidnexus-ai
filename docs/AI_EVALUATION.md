# Đánh giá AI và thuật toán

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
