# Tuning Log - RAG Pipeline (Day 08 Lab)

## Baseline

```text
retrieval_mode = "dense"
chunk_size = 400
overlap = 80
top_k_search = 10
top_k_select = 3
use_rerank = False
generation = extractive grounded
```

Baseline weaknesses expected from the corpus:
- alias query `Approval Matrix` may miss `Access Control SOP`
- mixed keyword/natural-language docs make pure dense retrieval less stable
- unsupported questions like `ERR-403-AUTH` need a clean abstain path

## Variant 1

Changed only:

```text
retrieval_mode = "hybrid"
use_rerank = True
query_transform = expansion
```

Reason for choosing this variant:
- the dataset contains exact terms such as `P1`, `Level 3`, `Flash Sale`
- at least one known query is an alias problem
- rerank helps keep the final top-3 chunks tight and easier to cite

Expected improvement:
- better context recall on renamed documents
- more reliable numeric fact extraction
- fewer noisy chunks passed into answer synthesis

## Key observations

1. Retrieval quality mattered more than generation style for this dataset.
2. Alias handling was a more valuable improvement than increasing `top_k`.
3. Abstain behavior must be explicit, otherwise unsupported queries look deceptively plausible.

## Next step if there is more time

1. Replace the local pseudo-embedding with a real embedding model.
2. Add a stricter reranker for cross-document questions.
3. Expand evaluation slices for alias, abstain, and multi-hop queries separately.
