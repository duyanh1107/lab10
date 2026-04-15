# Data Contract - Lab Day 10

This document extends `contracts/data_contract.yaml`.

## 1. Source Map

| Source | Ingest Method | Main Failure Mode | Metric / Alert |
|---|---|---|---|
| `policy_export_dirty.csv` | batch CSV export | wrong `doc_id`, duplicate chunks, stale refund window | quarantine count, expectation halt |
| internal knowledge docs | copied into `data/docs/` | outdated version text, missing effective date | freshness + manual doc review |

## 2. Cleaned Schema

| Column | Type | Required | Notes |
|---|---|---|---|
| `chunk_id` | string | yes | stable identifier for idempotent upsert |
| `doc_id` | string | yes | canonical logical document key |
| `chunk_text` | string | yes | cleaned text used for embedding |
| `effective_date` | date | yes | ISO `YYYY-MM-DD` after normalization |
| `exported_at` | datetime | yes | source-export timestamp for freshness |

## 3. Quarantine Policy

Rows go to quarantine when:
- `doc_id` is not in the allowlist
- `effective_date` is missing or invalid
- HR policy is older than the accepted minimum version
- `chunk_text` is empty
- the chunk is a duplicate of an earlier row

Quarantine rows are not embedded. They should be reviewed before reintroducing them to the canonical export.

## 4. Canonical Version Rules

- refund policy source of truth: `policy_refund_v4`
- HR minimum accepted effective date: `2026-01-01`
- freshness SLA is measured at publish time from the manifest

The main purpose of this contract is to keep Day 08 and Day 09 from serving stale or contradictory chunks.
