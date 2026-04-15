# Quality Report - Lab Day 10

**run_id:** `ci-smoke3`  
**Ngày:** 2026-04-15

## 1. Tóm tắt số liệu

| Chỉ số | Trước | Sau | Ghi chú |
|---|---|---|---|
| raw_records | 10 | 10 | raw export giữ nguyên |
| cleaned_records | N/A | 6 | sau clean |
| quarantine_records | N/A | 4 | unknown doc, stale HR, missing fields |
| Expectation halt? | N/A | No | tất cả expectation nội dung pass |

## 2. Before / after retrieval

Artifact chính: `artifacts/eval/before_after_eval.csv`

Trọng tâm:
- `q_refund_window`: phải chứa `7 ngày` và không được chứa `14 ngày làm việc`
- `q_leave_version`: phải ưu tiên `hr_leave_policy` và không còn `10 ngày phép năm`

Trong run chuẩn `ci-smoke3`, expectation `refund_no_stale_14d_window` đã pass, nên cleaned snapshot không còn stale refund phrase trước khi đi vào bước retrieval.

## 3. Freshness & monitor

Kết quả freshness cho `manifest_ci-smoke3.json` là `FAIL` vì:
- `latest_exported_at = 2026-04-10T08:00:00`
- SLA = 24 giờ
- ngày chạy là 2026-04-15

Đây là failure hợp lệ ở lớp monitoring, không phải failure của transform.

## 4. Corruption Inject

Kịch bản inject được thiết kế là bỏ refund fix hoặc bỏ validate để stale chunk có thể lọt vào serving layer. Khi đó câu refund window là slice quan trọng nhất để chứng minh before/after.

## 5. Hạn chế

- Môi trường hiện tại không có `chromadb`, nên retrieval/grading dùng local embed snapshot fallback.
- Freshness mới đo một boundary.
- Chưa có bộ câu eval lớn hơn ngoài các slice chính.
