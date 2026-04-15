# Báo Cáo Cá Nhân - Lab Day 08: RAG Pipeline

**Họ và tên:** duyan  
**Vai trò trong nhóm:** Tech Lead / Retrieval Owner / Eval Owner / Documentation Owner  
**Ngày nộp:** 2026-04-15

## 1. Tôi đã làm gì trong lab này?

Tôi làm toàn bộ pipeline vì đây là one-man team. Phần chính tôi phụ trách là [index.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day08/lab/index.py>), [rag_answer.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day08/lab/rag_answer.py>) và [eval.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day08/lab/eval.py>). Ở Sprint 1 tôi viết lại bước preprocess, chunk theo section, và tạo local JSON index để không phụ thuộc ChromaDB thật. Ở Sprint 2 và 3 tôi làm dense retrieval, hybrid retrieval, rerank nhẹ và extractive answer có citation. Ở Sprint 4 tôi chạy scorecard và xuất `scorecard_baseline.md`, `scorecard_variant.md`, cùng `ab_comparison.csv`. Vì chỉ có một người, tôi cũng đồng thời điền kiến trúc và tuning log để bảo đảm code và docs khớp nhau.

## 2. Điều tôi hiểu rõ hơn sau lab này

Sau lab này tôi hiểu rõ hơn rằng RAG sai không đồng nghĩa với model “ngu”. Phần retrieval và cấu trúc context ảnh hưởng trực tiếp tới chất lượng trả lời. Ví dụ, chỉ cần retrieve nhầm section thì answer vẫn có thể trông hợp lý nhưng thực chất trả lời sai chủ điểm. Tôi cũng thấy query transformation không phải lúc nào cũng cần, nhưng rất có ích khi user dùng alias như `Approval Matrix` trong khi tài liệu thật được đặt tên là `Access Control SOP`. Một điểm nữa là citation không chỉ để đẹp; nó ép tôi phải giữ metadata nhất quán từ lúc index tới lúc answer.

## 3. Điều tôi ngạc nhiên hoặc gặp khó khăn

Khó khăn lớn nhất là môi trường hiện tại không có `chromadb` và terminal Windows dùng `cp1252`, nên ngay cả khi logic đúng thì script vẫn có thể crash vì in tiếng Việt ra console. Tôi đã phải sửa theo hướng pragmatic: reconfigure stdout sang UTF-8 và thay vector store thật bằng local JSON index để tránh bị block bởi dependency. Điều ngạc nhiên là sau khi bỏ LLM thật và dùng extractive synthesis, faithfulness vẫn khá ổn, trong khi completeness lại phụ thuộc nặng vào việc retrieve đúng nguồn. Nghĩa là với corpus nhỏ, một pipeline đơn giản nhưng grounded có thể hiệu quả hơn một pipeline “xịn” nhưng khó chạy.

## 4. Phân tích một câu hỏi trong scorecard

Tôi chọn câu `q07: Approval Matrix để cấp quyền hệ thống là tài liệu nào?`. Với baseline dense, câu này có vấn đề vì user hỏi bằng alias, còn tên tài liệu thật là `Access Control SOP`. Trong `ab_comparison.csv`, baseline cho câu này chỉ ở mức completeness trung bình, dù context recall vẫn chạm expected source. Root cause là retrieval chưa đủ nhạy với alias, và answer layer phải dựa vào đúng chunk để diễn giải quan hệ giữa tên cũ và tên mới. Tôi xử lý bằng cách thêm query expansion trong variant: nếu query có `approval matrix` thì thêm cụm `Access Control SOP` trước khi retrieve. Kết quả là variant giữ được context recall `5/5` ổn định hơn, và câu trả lời trực tiếp hơn. Điều này cho tôi thấy một thay đổi nhỏ ở truy vấn đôi khi hiệu quả hơn nhiều so với tăng `top_k`.

## 5. Nếu có thêm thời gian, tôi sẽ làm gì?

Tôi sẽ thay local pseudo-embedding bằng embedding thật và thêm một reranker mạnh hơn cho các câu multi-hop. Lý do là scorecard cho thấy completeness vẫn chưa thật cao ở một số câu cần ghép nhiều chi tiết, dù context recall đã tốt.
