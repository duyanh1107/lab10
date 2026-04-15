# Architecture - RAG Pipeline (Day 08 Lab)

## 1. Overview

The system is an internal assistant for CS and IT Helpdesk. It indexes five policy/support documents, retrieves grounded evidence for each user query, and returns short answers with citations instead of relying on free-form model memory.

```text
Raw docs -> preprocess -> section chunking -> local JSON index
User query -> dense/hybrid retrieve -> rerank/select -> grounded extractive answer
```

## 2. Indexing Pipeline

| File | Source | Department | Chunks |
|---|---|---|---|
| `policy_refund_v4.txt` | `policy/refund-v4.pdf` | CS | section-based |
| `sla_p1_2026.txt` | `support/sla-p1-2026.pdf` | IT | section-based |
| `access_control_sop.txt` | `it/access-control-sop.md` | IT Security | section-based |
| `it_helpdesk_faq.txt` | `support/helpdesk-faq.md` | IT | section-based |
| `hr_leave_policy.txt` | `hr/leave-policy-2026.pdf` | HR | section-based |

| Parameter | Value | Reason |
|---|---|---|
| Chunk size | ~400 tokens | Large enough to keep one policy clause together |
| Overlap | ~80 tokens | Keeps continuity across long sections |
| Chunking strategy | heading first, paragraph fallback | Matches the structure of policy/SLA docs |
| Metadata | source, section, effective_date, department, access | Supports citation, filtering, and freshness reasoning |

Embedding is implemented as a deterministic local pseudo-vector so the lab stays runnable offline. The store is a local JSON index under `chroma_db/rag_lab_index.json`.

## 3. Retrieval Pipeline

### Baseline

| Parameter | Value |
|---|---|
| Strategy | dense-style local vector + token overlap |
| Top-k search | 10 |
| Top-k select | 3 |
| Rerank | off |

### Variant

| Parameter | Value | Change vs baseline |
|---|---|---|
| Strategy | hybrid | adds lexical retrieval and alias handling |
| Top-k search | 10 | unchanged |
| Top-k select | 3 | unchanged |
| Rerank | on | rescoring by query-token overlap |
| Query transform | expansion | helps alias queries like `Approval Matrix` |

Hybrid + rerank was chosen because the corpus mixes natural-language procedures with exact labels such as `P1`, `Level 3`, and renamed documents.

## 4. Generation

The answer layer is grounded and extractive. Instead of free-form generation, it selects supporting sentences from retrieved chunks and appends citations like `[1]`.

| Parameter | Value |
|---|---|
| Generation style | extractive grounded answer |
| Temperature | 0 equivalent |
| Max output | short factual answer |
| Abstain rule | return `Không đủ dữ liệu...` when retrieval is weak |

## 5. Failure Modes

| Failure mode | Symptom | Check |
|---|---|---|
| Chunking too coarse | answer drifts across clauses | inspect `list_chunks()` |
| Alias mismatch | expected doc not retrieved | compare dense vs hybrid |
| Missing abstain | model invents unsupported answer | inspect low-score retrieval cases |
| Stale source | wrong version phrase appears | verify metadata and source text |

## 6. Diagram

```mermaid
graph LR
    A[Docs] --> B[Preprocess]
    B --> C[Chunk by Section]
    C --> D[Local JSON Index]
    E[User Query] --> F[Dense or Hybrid Retrieval]
    F --> G[Rerank Top Candidates]
    G --> H[Extractive Grounded Answer]
    H --> I[Answer with Citation]
```
