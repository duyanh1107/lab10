# Bao cao ca nhan - reference nop LMS

**Ho va ten:** duyan  
**Mo hinh nhom:** One-man team  
**Vai tro:** Ingestion / Cleaning / Embed / Monitoring / Documentation  
**Do dai tham chieu:** ~450-550 tu

---

## 1. Phu trach

Toi phu trach toan bo bai Day 10 vi day la bai lam one-man team. Phan code chinh nam o `etl_pipeline.py`, `transform/cleaning_rules.py`, `quality/expectations.py`, `eval_retrieval.py` va `grading_run.py`. Ngoai code, toi cung hoan thien `docs/pipeline_architecture.md`, `docs/data_contract.md`, `docs/runbook.md`, `docs/quality_report.md`, `reports/group_report.md` va `reports/individual/duyan.md`.

Bang chung trong repo la artifact da sinh ra tu pipeline gom `artifacts/manifests/manifest_submit-d10.json`, `artifacts/eval/before_after_eval.csv`, `artifacts/eval/grading_run.jsonl` va log embed snapshot fallback trong `artifacts/logs/`.

## 2. Quyet dinh ky thuat

Quyet dinh ky thuat quan trong nhat cua toi la tach ro hai lop loi: loi noi dung du lieu va loi freshness. Trong pipeline nay, cac gia tri sai format nhu `exported_at` khong duoc de di tiep vao cleaned layer, ma bi chuyen vao quarantine hoac bi chan boi expectation. Nguoc lai, freshness duoc giu o lop monitoring: pipeline van co the chay xong, nhung manifest phai ghi ro trang thai stale neu snapshot nguon qua cu.

Toi cung chon huong giu tinh idempotent cho buoc publish. Khi khong co `chromadb`, he thong ghi local embed snapshot de van co the eval va grading offline. Cach lam nay giup bai nop khong bi gay chi vi thieu dependency, nhung van giu duoc bang chung retrieval sau cleaning.

## 3. Su co / anomaly

Su co de nhin thay nhat la stale refund window va stale HR version. Neu khong clean dung, retrieval co the loi ra cum `14 ngay lam viec` hoac `10 ngay phep nam`, trong khi chinh sach hien hanh la `7 ngay lam viec` va `12 ngay phep nam`. Ngoai ra, freshness check cua run chuan tra `FAIL` vi `latest_exported_at = 2026-04-10T08:00:00` trong khi ngay chay la 2026-04-15. Toi xem day la anomaly hop le cua du lieu nguon, khong phai bug cua code.

Fix cua toi la bo sung rule normalize `exported_at`, strip control chars, normalize whitespace/dash, va bo sung expectation `exported_at_iso_datetime` cung `chunk_id_unique`. Nhieu diem trong Day 10 duoc dam bao khong bang mot rule don le, ma bang su ket hop giua clean, expectation, eval va manifest.

## 4. Before / after

Bang chung before/after nam trong `artifacts/eval/before_after_eval.csv`. Dong `q_refund_window` cho thay cleaned retrieval chi con surface dap an `7 ngay` va `hits_forbidden=no`, tuc la stale phrase `14 ngay lam viec` da khong con lot vao ket qua phuc vu. Dong `q_leave_version` cho thay `top1_doc_expected=yes`, nghia la retrieval uu tien dung tai lieu `hr_leave_policy` cua policy hien hanh.

Voi bo `grading_questions.json` moi, file `artifacts/eval/grading_run.jsonl` cung cho thay ca ba cau `gq_d10_01` den `gq_d10_03` deu dat tieu chi. Day la bang chung truc tiep nhat de noi rang cleaning va version control o Day 10 da bao ve duoc layer hoi dap va grading.

## 5. Cai tien neu co them 2 gio

Neu co them 2 gio, toi se day tiep theo huong Distinction: dua cutoff rule va freshness config doc tu contract/env thay vi de trong code, dong thoi do freshness o 2 boundary rieng biet la ingest boundary va publish boundary. Cach nay se giup quality report ro hon ve viec du lieu cu ngay tu luc nhan vao hay chi cu tai luc phat hanh ra serving layer.
