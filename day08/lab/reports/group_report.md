# Báo Cáo Nhóm - Lab Day 08: Full RAG Pipeline

**Tên nhóm:** One-man team - duyan  
**Thành viên:**

| Tên | Vai trò | Email |
|---|---|---|
| duyan | Tech Lead / Retrieval Owner / Eval Owner / Documentation Owner | duyan@local |

**Ngày nộp:** 2026-04-15  
**Repo:** `Lecture-Day-08-09-10/day08/lab`

## 1. Pipeline nhóm đã xây dựng

Pipeline được triển khai theo hướng offline-safe để vẫn chạy được trong môi trường lab không có API key. `index.py` đọc 5 tài liệu trong `data/docs/`, tách metadata từ header, chunk theo section trước rồi mới fallback theo paragraph khi section dài. Cấu hình chính là `chunk_size=400` và `overlap=80`, đủ để giữ một điều khoản chính sách hoặc một block SLA liền mạch.

Ở bước retrieval, baseline dùng local pseudo-vector cộng token overlap để thay cho embedding service bên ngoài. Variant dùng hybrid retrieval với query expansion và rerank nhẹ. Quyết định này xuất phát từ việc corpus vừa có câu văn tự nhiên vừa có cụm rất đặc trưng như `P1`, `Level 3`, `Flash Sale`, `Approval Matrix`.

## 2. Quyết định kỹ thuật quan trọng nhất

Quyết định lớn nhất là không phụ thuộc trực tiếp vào OpenAI/Gemini hoặc ChromaDB cho bản nộp cơ bản. Tôi cân nhắc hai hướng: một là giữ đúng khung mẫu ban đầu với embedding thật và LLM thật; hai là chuyển sang local retrieval/extractive answering để đảm bảo `python index.py`, `python rag_answer.py`, và `python eval.py` đều chạy ổn trên máy hiện tại. Tôi chọn hướng hai vì tiêu chí chấm của lab ưu tiên pipeline chạy được, có evidence, và có khả năng abstain hơn là phụ thuộc dịch vụ ngoài.

Bằng chứng từ scorecard cho thấy hướng này vẫn đủ tạo giá trị. Baseline đạt trung bình `faithfulness 4.10/5`, `context_recall 4.20/5`, `completeness 3.20/5`. Variant hybrid+rerrank nâng `context_recall` lên `5.00/5` và `completeness` lên `4.00/5`, dù `faithfulness` giảm nhẹ còn `4.00/5`. Điều đó xác nhận retrieval là đòn bẩy chính của bài này.

## 3. Kết quả grading substitute

Repo gốc không có `grading_questions.json` public, nên tôi dùng toàn bộ `data/test_questions.json` làm bộ grading substitute để tạo `results/scorecard_baseline.md`, `results/scorecard_variant.md`, và `results/ab_comparison.csv`. Cách này không thay hidden grading thật của lớp, nhưng đủ để chứng minh pipeline chạy end-to-end, có variant, có A/B delta, và có thể log kết quả theo format nộp bài.

## 4. Điều học được

Điểm rõ nhất là phần answer không phải nút thắt chính; retrieval mới là chỗ làm hệ thống đúng hay sai. Alias query như `Approval Matrix` hoặc các câu cần numeric fact chỉ cải thiện rõ khi thêm hybrid/query expansion. Tôi cũng thấy abstain là cơ chế bắt buộc: câu `ERR-403-AUTH` nếu không ép abstain sẽ rất dễ trả lời bịa.

## 5. Phân công

Vì đây là one-man team, tôi phụ trách toàn bộ:

| Thành viên | Phần đã làm | Sprint |
|---|---|---|
| duyan | indexing, retrieval, evaluation, docs, reports | 1-4 |
