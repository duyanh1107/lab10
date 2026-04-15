# Pipeline Architecture - Lab Day 10

## 1. Flow

```text
raw CSV export
  -> clean_rows()
  -> cleaned CSV + quarantine CSV
  -> run_expectations()
  -> embed snapshot to Chroma
  -> manifest + freshness check
  -> serve Day 08 / Day 09 retrieval
```

Observability points:
- `run_id` is generated per run
- quarantine rows are written to `artifacts/quarantine/`
- manifests are written to `artifacts/manifests/`
- freshness is checked from the manifest publish boundary

## 2. Responsibility Boundaries

| Component | Input | Output | Owner |
|---|---|---|---|
| Ingest | raw CSV export | in-memory rows | ingestion owner |
| Transform | raw rows | cleaned rows + quarantine rows | cleaning/quality owner |
| Quality | cleaned rows | expectation results + halt decision | quality owner |
| Embed | cleaned CSV | Chroma snapshot | embed owner |
| Monitor | manifest | PASS/WARN/FAIL freshness signal | monitoring owner |

## 3. Idempotency

Embedding uses stable `chunk_id` values and upserts them into the collection. Before publishing, the pipeline prunes chunk IDs that are no longer present in the cleaned snapshot, which prevents stale vectors from surviving across reruns.

## 4. Relation To Day 09

Day 10 is the data-preparation layer for the same knowledge base used by Day 08 and Day 09. If the cleaned export is stale or dirty, both the single-agent RAG flow and the supervisor-worker flow will retrieve bad evidence.

## 5. Known Risks

1. Cleaning rules are still mostly hard-coded.
2. The pipeline assumes one canonical raw CSV shape.
3. Freshness uses publish/export timestamps only; it does not read source-system watermarks.
