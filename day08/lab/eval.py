"""
eval.py - heuristic scorecard for the Day 08 lab.
"""

import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from rag_answer import rag_answer

TEST_QUESTIONS_PATH = Path(__file__).parent / "data" / "test_questions.json"
RESULTS_DIR = Path(__file__).parent / "results"

BASELINE_CONFIG = {
    "retrieval_mode": "dense",
    "top_k_search": 10,
    "top_k_select": 3,
    "use_rerank": False,
    "label": "baseline_dense",
}

VARIANT_CONFIG = {
    "retrieval_mode": "hybrid",
    "top_k_search": 10,
    "top_k_select": 3,
    "use_rerank": True,
    "label": "variant_hybrid_rerank",
}


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"\w+", (text or "").lower()))


def _score_overlap(a: str, b: str) -> float:
    ta = _tokens(a)
    tb = _tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(1, len(ta))


def _to_5_scale(value: float) -> int:
    if value >= 0.9:
        return 5
    if value >= 0.7:
        return 4
    if value >= 0.5:
        return 3
    if value >= 0.25:
        return 2
    return 1


def score_faithfulness(answer: str, chunks_used: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not chunks_used:
        return {"score": 5 if "không đủ" in answer.lower() else 1, "notes": "No context returned"}
    context = " ".join(chunk["text"] for chunk in chunks_used)
    overlap = _score_overlap(answer, context)
    return {"score": _to_5_scale(overlap), "notes": f"answer-context overlap={overlap:.2f}"}


def score_answer_relevance(query: str, answer: str) -> Dict[str, Any]:
    overlap = _score_overlap(query, answer)
    return {"score": _to_5_scale(overlap), "notes": f"query-answer overlap={overlap:.2f}"}


def score_context_recall(chunks_used: List[Dict[str, Any]], expected_sources: List[str]) -> Dict[str, Any]:
    if not expected_sources:
        return {"score": 5 if not chunks_used or "unknown" not in {c.get("metadata", {}).get("source", "") for c in chunks_used} else 3, "recall": None, "notes": "No expected sources"}
    retrieved_sources = {c.get("metadata", {}).get("source", "").lower() for c in chunks_used}
    found = 0
    missing = []
    for expected in expected_sources:
        expected_name = expected.split("/")[-1].lower().replace(".pdf", "").replace(".md", "")
        matched = any(expected_name in src for src in retrieved_sources)
        if matched:
            found += 1
        else:
            missing.append(expected)
    recall = found / len(expected_sources)
    return {
        "score": _to_5_scale(recall),
        "recall": recall,
        "notes": f"found={found}/{len(expected_sources)} missing={missing}",
    }


def score_completeness(query: str, answer: str, expected_answer: str) -> Dict[str, Any]:
    overlap = _score_overlap(expected_answer, answer)
    return {"score": _to_5_scale(overlap), "notes": f"expected-answer overlap={overlap:.2f}"}


def run_scorecard(
    config: Dict[str, Any],
    test_questions: Optional[List[Dict[str, Any]]] = None,
    verbose: bool = True,
) -> List[Dict[str, Any]]:
    if test_questions is None:
        test_questions = json.loads(TEST_QUESTIONS_PATH.read_text(encoding="utf-8"))

    results: List[Dict[str, Any]] = []
    for q in test_questions:
        result = rag_answer(
            query=q["question"],
            retrieval_mode=config["retrieval_mode"],
            top_k_search=config["top_k_search"],
            top_k_select=config["top_k_select"],
            use_rerank=config["use_rerank"],
        )
        answer = result["answer"]
        chunks_used = result["chunks_used"]
        faith = score_faithfulness(answer, chunks_used)
        relevance = score_answer_relevance(q["question"], answer)
        recall = score_context_recall(chunks_used, q.get("expected_sources", []))
        complete = score_completeness(q["question"], answer, q.get("expected_answer", ""))
        row = {
            "id": q["id"],
            "category": q.get("category", ""),
            "query": q["question"],
            "answer": answer,
            "expected_answer": q.get("expected_answer", ""),
            "faithfulness": faith["score"],
            "faithfulness_notes": faith["notes"],
            "relevance": relevance["score"],
            "relevance_notes": relevance["notes"],
            "context_recall": recall["score"],
            "context_recall_notes": recall["notes"],
            "completeness": complete["score"],
            "completeness_notes": complete["notes"],
            "config_label": config["label"],
        }
        results.append(row)
        if verbose:
            print(f"[{q['id']}] F={faith['score']} R={relevance['score']} Ctx={recall['score']} Comp={complete['score']}")
    return results


def compare_ab(baseline_results: List[Dict[str, Any]], variant_results: List[Dict[str, Any]], output_csv: Optional[str] = None) -> None:
    metrics = ["faithfulness", "relevance", "context_recall", "completeness"]
    print(f"{'Metric':<20} {'Baseline':>10} {'Variant':>10} {'Delta':>8}")
    for metric in metrics:
        b_avg = sum(r[metric] for r in baseline_results) / len(baseline_results)
        v_avg = sum(r[metric] for r in variant_results) / len(variant_results)
        print(f"{metric:<20} {b_avg:>10.2f} {v_avg:>10.2f} {v_avg - b_avg:>8.2f}")

    if output_csv:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        combined = baseline_results + variant_results
        with (RESULTS_DIR / output_csv).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=combined[0].keys())
            writer.writeheader()
            writer.writerows(combined)


def generate_scorecard_summary(results: List[Dict[str, Any]], label: str) -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    metrics = ["faithfulness", "relevance", "context_recall", "completeness"]
    lines = [f"# Scorecard: {label}", f"Generated: {timestamp}", "", "## Summary", "", "| Metric | Average |", "|---|---|"]
    for metric in metrics:
        avg = sum(r[metric] for r in results) / len(results)
        lines.append(f"| {metric} | {avg:.2f}/5 |")
    lines.extend(["", "## Per Question", "", "| ID | F | R | Ctx | Comp |", "|---|---|---|---|---|"])
    for row in results:
        lines.append(f"| {row['id']} | {row['faithfulness']} | {row['relevance']} | {row['context_recall']} | {row['completeness']} |")
    return "\n".join(lines)


if __name__ == "__main__":
    questions = json.loads(TEST_QUESTIONS_PATH.read_text(encoding="utf-8"))
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    baseline = run_scorecard(BASELINE_CONFIG, questions, verbose=True)
    variant = run_scorecard(VARIANT_CONFIG, questions, verbose=True)
    (RESULTS_DIR / "scorecard_baseline.md").write_text(generate_scorecard_summary(baseline, BASELINE_CONFIG["label"]), encoding="utf-8")
    (RESULTS_DIR / "scorecard_variant.md").write_text(generate_scorecard_summary(variant, VARIANT_CONFIG["label"]), encoding="utf-8")
    compare_ab(baseline, variant, output_csv="ab_comparison.csv")
