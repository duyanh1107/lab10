# Báo Cáo Cá Nhân - Lab Day 10: Data Pipeline & Observability

**Họ và tên:** duyan  
**Vai trò:** Ingestion / Cleaning / Embed / Monitoring  
**Ngày nộp:** 2026-04-15

## 1. Tôi phụ trách phần nào?

Vì đây là one-man team, tôi phụ trách toàn bộ pipeline Day 10. File chính tôi làm là [etl_pipeline.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day10/lab/etl_pipeline.py>), [transform/cleaning_rules.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day10/lab/transform/cleaning_rules.py>), [quality/expectations.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day10/lab/quality/expectations.py>) và [monitoring/freshness_check.py](</c:/Users/duyan/Code/aithucchien/lab10/Lecture-Day-08-09-10/day10/lab/monitoring/freshness_check.py>). Tôi cũng bổ sung fallback local snapshot cho `eval_retrieval.py` và `grading_run.py` để repo vẫn tạo được evidence trong môi trường không cài `chromadb`. Vì không có git repo ở workspace, bằng chứng ownership của tôi nằm ở chỗ các artifact `cleaned_ci-smoke3.csv`, `quarantine_ci-smoke3.csv`, `manifest_ci-smoke3.json` và `run_ci-smoke3.log` đều khớp trực tiếp với code tôi đã sửa.

## 2. Một quyết định kỹ thuật

Quyết định kỹ thuật quan trọng nhất của tôi là không để bước embed làm chết toàn bộ pipeline khi thiếu `chromadb`. Nếu giữ đúng template gốc, `etl_pipeline.py run` sẽ fail ngay ở bước import dependency và tôi sẽ không có manifest, log hoàn chỉnh hay freshness signal. Tôi đổi sang hướng fallback: nếu không có `chromadb`, pipeline ghi local snapshot vào `artifacts/logs/embed_snapshot_<run_id>.json` và vẫn tiếp tục tạo manifest/freshness.

Trade-off là snapshot fallback không thay thế vector DB thật, nên nó chỉ phù hợp cho submission/demo chứ không đại diện hoàn toàn cho serving production. Nhưng trong bối cảnh lab, quyết định này hợp lý vì giúp chứng minh lớp data pipeline hoạt động xuyên suốt và cho phép `eval_retrieval.py` hoặc `grading_run.py` dùng cùng snapshot để tạo evidence tiếp theo.

## 3. Một lỗi hoặc anomaly đã xử lý

Anomaly rõ nhất là freshness. Sau khi chạy `python etl_pipeline.py run --run-id ci-smoke3`, pipeline pass hết expectation nội dung nhưng vẫn ghi:
`freshness_check=FAIL {"latest_exported_at": "2026-04-10T08:00:00", ...}`

Ban đầu điều này có vẻ như pipeline sai, vì run vừa chạy xong. Sau khi đọc lại manifest và logic freshness, tôi nhận ra đây là hành vi đúng: freshness đang đo tuổi dữ liệu nguồn, không đo tuổi của lần chạy ETL. Root cause không nằm ở transform hay expectation, mà nằm ở `latest_exported_at` trong raw export cũ hơn SLA 24 giờ so với ngày chạy 2026-04-15. Tôi giữ nguyên kết quả `FAIL` và giải thích nó trong runbook thay vì “fix cho xanh” một cách giả tạo.

## 4. Bằng chứng trước / sau

Run chính tôi dùng là `ci-smoke3`. Từ `run_ci-smoke3.log`:
- `raw_records=10`
- `cleaned_records=6`
- `quarantine_records=4`
- `refund_no_stale_14d_window` pass

Điều này cho thấy pipeline đã loại 4 dòng bẩn khỏi raw export, trong đó có unknown `doc_id`, missing fields và stale HR version. Ở bước tiếp theo, CSV eval sẽ dùng cleaned snapshot này để chứng minh câu refund window không còn `14 ngày làm việc`.

## 5. Cải tiến tiếp theo

Nếu có thêm 2 giờ, tôi sẽ thêm đo freshness ở cả ingest boundary lẫn publish boundary. Hiện tại pipeline mới đo ở publish/export boundary nên đã đủ để bắt stale source, nhưng chưa giúp phân biệt rõ “nguồn chậm” với “pipeline chạy chậm”.
