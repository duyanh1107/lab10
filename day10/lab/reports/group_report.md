# Báo Cáo Nhóm - Lab Day 10: Data Pipeline & Data Observability

**Tên nhóm:** One-man team - duyan  
**Thành viên:**

| Tên | Vai trò (Day 10) | Email |
|---|---|---|
| duyan | Ingestion / Cleaning / Embed / Monitoring / Docs | duyan@local |

**Ngày nộp:** 2026-04-15  
**Repo:** `Lecture-Day-08-09-10/day10/lab`

## 1. Pipeline tổng quan

Pipeline của tôi bắt đầu từ raw CSV `data/raw/policy_export_dirty.csv`, sau đó chạy qua `clean_rows()`, `run_expectations()`, embed snapshot, rồi ghi manifest và freshness status. Entry point chính là `python etl_pipeline.py run --run-id ci-smoke3`. `run_id` được ghi ngay đầu log trong `artifacts/logs/run_ci-smoke3.log`, đồng thời đi vào manifest tại `artifacts/manifests/manifest_ci-smoke3.json`.

Vì môi trường hiện tại chưa có `chromadb`, tôi thêm fallback local snapshot ở bước embed. Điều này giúp pipeline vẫn hoàn thành đầy đủ cleaned CSV, quarantine CSV, log, manifest và freshness check thay vì fail ở giữa. Mục tiêu của tôi là bảo đảm phần data layer vẫn có thể chứng minh ingest-clean-validate-publish chạy xuyên suốt, ngay cả khi backend vector store không có sẵn.

## 2. Cleaning & expectation

Baseline đã có allowlist `doc_id`, chuẩn hoá `effective_date`, quarantine HR stale version, fix refund 14->7 và dedupe. Tôi mở rộng thêm các rule sau trong `transform/cleaning_rules.py`:
- strip control chars/BOM và normalize `doc_id` về lowercase
- normalize `exported_at` và quarantine timestamp sai format
- normalize whitespace/dash trong `chunk_text` trước dedupe

Trong `quality/expectations.py` tôi thêm:
- `exported_at_iso_datetime` với severity `halt`
- `chunk_id_unique` với severity `warn`

### 2a. metric_impact

| Rule / Expectation mới | Trước | Sau / khi inject | Chứng cứ |
|---|---|---|---|
| normalize `exported_at` | chưa có kiểm tra riêng | rows malformed sẽ vào quarantine thay vì lọt vào cleaned | code + log rule |
| strip control chars/BOM | text/doc_id bẩn dễ lệch dedupe | cleaned text ổn định hơn trước dedupe | code diff |
| normalize dash/whitespace | text cùng nghĩa có thể khác key dedupe | key dedupe nhất quán hơn | code diff |
| `exported_at_iso_datetime` | không đo | pass trong `run_ci-smoke3.log` | log expectation |
| `chunk_id_unique` | không đo | pass trong `run_ci-smoke3.log` | log expectation |

Ví dụ expectation fail có chủ đích nằm ở freshness chứ không phải schema: cùng run `ci-smoke3`, pipeline pass quality nhưng freshness trả `FAIL` vì `latest_exported_at` là `2026-04-10T08:00:00`, lớn hơn SLA 24 giờ so với ngày chạy 2026-04-15.

## 3. Before / after ảnh hưởng retrieval

Kịch bản inject là bỏ fix refund hoặc bỏ validate để stale refund window có cơ hội lọt vào serving layer. Tôi giữ một run chuẩn `ci-smoke3` đã fix refund 14->7 và sẽ sinh thêm CSV eval từ cleaned snapshot. Với run chuẩn, log cho thấy `refund_no_stale_14d_window` pass, còn manifest vẫn ghi freshness fail do dữ liệu nguồn cũ. Điều này giúp tách rõ hai loại sự cố: dữ liệu đúng nội dung nhưng stale theo thời gian, và dữ liệu sai nội dung ngay từ bước clean.

Kỳ vọng before/after quan trọng nhất là câu `q_refund_window`: trước fix có thể thấy `14 ngày làm việc`, sau fix chỉ còn `7 ngày làm việc`. Merit slice thứ hai là `q_leave_version`, nơi top-1 phải khớp `hr_leave_policy` và không còn cụm `10 ngày phép năm`.

## 4. Freshness & monitoring

Tôi giữ SLA freshness mặc định 24 giờ. Với manifest hiện tại, kết quả là `FAIL`, và tôi xem đây là hành vi đúng chứ không phải bug. PASS/WARN/FAIL được hiểu ở publish boundary: dù pipeline vừa chạy xong, nếu dữ liệu nguồn đã cũ thì hệ thống vẫn phải báo đỏ để Day 08/09 không phục vụ như thể dữ liệu còn tươi.

## 5. Liên hệ Day 09

Day 10 là lớp tiền xử lý cho cùng knowledge base mà Day 09 sử dụng. Nếu cleaned export còn stale refund window hoặc stale HR version, supervisor-worker ở Day 09 vẫn sẽ retrieve sai bằng chứng. Vì vậy Day 10 không chỉ “dọn dữ liệu” mà còn đóng vai trò guardrail trước khi multi-agent flow được phép phục vụ.

## 6. Rủi ro còn lại

- fallback snapshot không thay thế hoàn toàn vector DB thật
- freshness hiện mới đo một boundary publish/export
- cần thêm `quality_report.md`, eval CSV và grading JSONL để hoàn thiện bộ artifact chấm
