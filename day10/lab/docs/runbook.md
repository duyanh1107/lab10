# Runbook - Lab Day 10

## Symptom

The assistant answers with stale business facts, for example `14 ngày` for refund eligibility instead of the current `7 ngày làm việc`.

## Detection

Check in this order:
1. expectation failure in `etl_pipeline.py run`
2. retrieval eval showing forbidden stale phrases
3. freshness failure from the latest manifest

## Diagnosis

| Step | Action | Expected Result |
|---|---|---|
| 1 | open the latest manifest in `artifacts/manifests/` | confirm `run_id`, counts, and `latest_exported_at` |
| 2 | inspect the latest quarantine CSV | identify rejected rows and reasons |
| 3 | rerun `python eval_retrieval.py --out artifacts/eval/check.csv` | confirm whether stale text still appears in top-k retrieval |
| 4 | if needed, rerun `python etl_pipeline.py freshness --manifest ...` | see PASS/WARN/FAIL and age details |

## Mitigation

1. Rerun the clean pipeline without inject flags.
2. Verify expectations pass.
3. Republish embeddings so stale chunk IDs are pruned.
4. Re-run retrieval evaluation to confirm the issue is gone.

## Prevention

1. Keep `refund_no_stale_14d_window` as a halt expectation.
2. Keep stable `chunk_id` plus prune-on-publish behavior.
3. Review quarantine spikes and freshness breaches through the alert channel `#data-quality-alerts`.
