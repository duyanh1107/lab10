# Báo Cáo Nhóm - Lab Day 09: Multi-Agent Orchestration

**Tên nhóm:** One-man team - duyan  
**Thành viên:**

| Tên | Vai trò | Email |
|---|---|---|
| duyan | Supervisor Owner / Worker Owner / MCP Owner / Trace & Docs Owner | duyan@local |

**Ngày nộp:** 2026-04-15  
**Repo:** `Lecture-Day-08-09-10/day09/lab`

## 1. Kiến trúc nhóm đã xây dựng

Hệ thống được refactor từ Day 08 sang pattern supervisor-worker để tăng khả năng debug và trace. `graph.py` giữ vai trò supervisor: đọc câu hỏi, gắn `route_reason`, `risk_high`, `needs_tool`, rồi chuyển cho `retrieval_worker` hoặc `policy_tool_worker`. Sau đó `synthesis_worker` luôn chạy cuối để tạo câu trả lời grounded. Tôi giữ kiến trúc ở mức Python thuần thay vì LangGraph thật để bảo đảm chạy được trong môi trường không cài thêm dependency orchestration.

Routing logic hiện là keyword-based. Câu thiên về SLA, FAQ, HR hoặc knowledge lookup sẽ đi retrieval. Câu hỏi có tính policy, access, exception như `Flash Sale`, `Level 3`, `license key` sẽ đi policy worker. MCP mock được tích hợp qua `mcp_server.py`, gồm `search_kb`, `get_ticket_info`, `check_access_permission`, `create_ticket`.

## 2. Quyết định kỹ thuật quan trọng nhất

Quyết định lớn nhất là giữ routing theo rule/keyword thay vì dùng LLM classifier. Tôi cân nhắc hai phương án. Phương án 1 là cho supervisor gọi LLM để phân loại loại task; ưu điểm là linh hoạt hơn, nhưng nhược điểm là tăng độ trễ, khó tái lập, và trong môi trường lab dễ phụ thuộc API key. Phương án 2 là keyword-based routing kết hợp `route_reason` rõ ràng; ưu điểm là deterministic, nhanh, dễ test và dễ sửa.

Tôi chọn phương án 2. Bằng chứng là `python eval_trace.py` chạy đủ 15 câu, sinh trace ổn định với phân phối route thực tế `retrieval_worker: 8/15`, `policy_tool_worker: 7/15`, `avg_confidence: 0.611`, `avg_latency_ms: 1`, và `mcp_usage_rate: 46%`. Với cấu hình này, tôi vẫn xử lý được các case policy exception như Flash Sale và các case cross-doc như Level 2 emergency access trong bối cảnh P1.

## 3. Kết quả trace và grading substitute

Repo không có `grading_questions.json` public sẵn, nên tôi dùng `test_questions.json` làm grading substitute để sinh trace đầy đủ và sẽ xuất thêm `artifacts/grading_run.jsonl` đúng format nộp bài. Các trace đã có `supervisor_route`, `route_reason`, `workers_called`, `mcp_tools_used`, `confidence` và `hitl_triggered`, đủ để debug theo rubric Day 09.

## 4. Điều bất ngờ nhất khi chuyển từ single sang multi-agent

Điều bất ngờ nhất là lợi ích lớn nhất không nằm ở “thông minh hơn” mà nằm ở “nhìn rõ hơn”. Day 08 có thể trả lời đúng, nhưng khi sai thì khó biết sai ở retrieve, policy logic hay answer synthesis. Sang Day 09, chỉ cần mở trace là biết worker nào đã được gọi, có dùng MCP hay không, và tại sao supervisor route như vậy. Việc này đặc biệt hữu ích cho câu khó như yêu cầu Level 3 trong sự cố P1: answer có thể chưa hoàn hảo, nhưng trace cho thấy rõ pipeline đã ghép access-control với incident context như thế nào.

## 5. Phân công

Vì đây là one-man team, toàn bộ kiến trúc, worker, MCP, trace và docs đều do tôi thực hiện.

| Thành viên | Phần đã làm | Sprint |
|---|---|---|
| duyan | supervisor, workers, MCP mock, trace analysis, docs, reports | 1-4 |
