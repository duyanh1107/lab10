# Báo Cáo Cá Nhân - Lab Day 09: Multi-Agent Orchestration

**Họ và tên:** duyan  
**Vai trò trong nhóm:** Supervisor Owner / Worker Owner / MCP Owner / Trace & Docs Owner  
**Ngày nộp:** 2026-04-15

## 1. Tôi phụ trách phần nào?

Vì đây là one-man team, tôi phụ trách toàn bộ stack của Day 09. File trung tâm là [graph.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day09/lab/graph.py>), nơi tôi viết `supervisor_node`, `route_decision`, `run_graph`, và `save_trace`. Tôi cũng viết lại ba worker trong [workers/retrieval.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day09/lab/workers/retrieval.py>), [workers/policy_tool.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day09/lab/workers/policy_tool.py>) và [workers/synthesis.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day09/lab/workers/synthesis.py>). Phần MCP mock nằm ở [mcp_server.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day09/lab/mcp_server.py>), còn trace analysis nằm ở [eval_trace.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day09/lab/eval_trace.py>). Vì không có git repo trong workspace hiện tại, bằng chứng ownership của tôi là toàn bộ report, docs và artifact trace đều khớp với các file tôi đã sửa trực tiếp.

## 2. Tôi đã ra một quyết định kỹ thuật gì?

Quyết định kỹ thuật quan trọng nhất của tôi là chọn keyword-based routing cho supervisor thay vì gọi LLM classifier. Nếu dùng LLM, supervisor có thể linh hoạt hơn với câu lạ, nhưng đổi lại sẽ chậm hơn, khó tái lập và phụ thuộc API bên ngoài. Trong bối cảnh lab này, tôi ưu tiên trace rõ ràng và deterministic hơn là “thông minh mềm”.

Tôi triển khai routing theo ba nhóm tín hiệu: policy/access keywords, retrieval keywords, và risk keywords. Ví dụ, câu có `Flash Sale`, `refund`, `Level 3`, `access` sẽ route sang policy worker; câu có `P1`, `SLA`, `ticket`, `remote` sẽ route sang retrieval worker. Nếu câu có mã lỗi kiểu `ERR-...` cộng với yêu cầu xử lý, supervisor chuyển qua `human_review` trước rồi mới fallback retrieval. Quyết định này tạo ra `route_reason` rõ, giúp trace đọc được ngay tại sao một câu đi theo nhánh nào. Khi chạy `eval_trace.py`, hệ thống ghi được phân phối route thực tế 8 câu retrieval và 7 câu policy trong một lượt 15 câu, cho thấy routing rule không bị lệch quá mạnh về một phía.

## 3. Tôi đã sửa một lỗi gì?

Một lỗi tôi gặp là `eval_trace.py` bị crash khi đọc trace JSON trên Windows vì file được mở bằng encoding mặc định `cp1252`. Triệu chứng là pipeline chạy xong 15 câu nhưng tới bước `analyze_traces()` thì nổ `UnicodeDecodeError`. Root cause là trace được ghi UTF-8, còn lúc đọc lại thì script không chỉ rõ `encoding="utf-8"`.

Tôi sửa bằng cách cập nhật toàn bộ chỗ đọc/ghi JSON trong `eval_trace.py` sang UTF-8 và reconfigure stdout để console không gãy khi in tiếng Việt. Sau khi sửa, `python eval_trace.py --analyze` chạy ổn và trả ra số liệu thật như `avg_confidence: 0.611`, `avg_latency_ms: 1`, `mcp_usage_rate: 46%`, `hitl_rate: 13%`. Đây là một bug nhỏ về I/O, nhưng nếu không sửa thì toàn bộ phần observability của Day 09 coi như unusable.

## 4. Tự đánh giá

Điểm mạnh nhất của tôi ở bài này là biến phần skeleton còn dang dở thành pipeline chạy được end-to-end, có trace đủ trường và có thể test từng worker độc lập. Điểm yếu là phần synthesis và multi-hop reasoning hiện vẫn rule-based khá nhiều, nên một số câu khó cho answer chưa thật “mượt” dù trace rất rõ. Nếu đội nhiều người hơn, tôi sẽ tách riêng phần supervisor/routing và phần synthesis để cải thiện chất lượng answer mà không ảnh hưởng tới observability.

## 5. Nếu có thêm 2h

Tôi sẽ thay keyword routing bằng một router lai: rule-based trước, fallback sang classifier nhẹ chỉ khi confidence route thấp. Lý do là trace hiện rất tốt, nhưng một số câu ở ranh giới retrieval/policy vẫn còn cần phân loại mềm hơn.
