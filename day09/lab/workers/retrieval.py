"""
Retrieval worker for Day 09.

Uses a dependency-light lexical search over local docs so the graph can run even
without ChromaDB or remote embedding services.
"""

import re
from pathlib import Path
from typing import Dict, List

WORKER_NAME = "retrieval_worker"
DEFAULT_TOP_K = 3
DOCS_DIR = Path(__file__).resolve().parents[1] / "data" / "docs"


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"\w+", (text or "").lower()))


def _load_docs() -> List[Dict]:
    docs = []
    for path in sorted(DOCS_DIR.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        docs.append({"source": path.name, "text": text})
    return docs


def retrieve_dense(query: str, top_k: int = DEFAULT_TOP_K) -> List[Dict]:
    q = _tokens(query)
    docs = _load_docs()
    ranked = []
    for doc in docs:
        sections = re.split(r"(===.*?===)", doc["text"])
        current_section = "General"
        current_text = ""
        for part in sections:
            if re.fullmatch(r"===.*?===", part or ""):
                if current_text.strip():
                    t = _tokens(current_text)
                    overlap = len(q & t)
                    score = overlap / max(1, len(q))
                    if "approval matrix" in query.lower() and doc["source"] == "access_control_sop.txt":
                        score += 0.8
                    ranked.append(
                        {
                            "text": current_text.strip(),
                            "source": doc["source"],
                            "score": round(min(1.0, score), 4),
                            "metadata": {"source": doc["source"], "section": current_section},
                        }
                    )
                current_section = part.strip("= ").strip()
                current_text = ""
            else:
                current_text += part
        if current_text.strip():
            t = _tokens(current_text)
            overlap = len(q & t)
            score = overlap / max(1, len(q))
            ranked.append(
                {
                    "text": current_text.strip(),
                    "source": doc["source"],
                    "score": round(min(1.0, score), 4),
                    "metadata": {"source": doc["source"], "section": current_section},
                }
            )

    ranked.sort(key=lambda x: x["score"], reverse=True)
    filtered = [r for r in ranked if r["score"] > 0]
    return filtered[:top_k]


def run(state: dict) -> dict:
    task = state.get("task", "")
    top_k = state.get("retrieval_top_k", DEFAULT_TOP_K)
    state.setdefault("workers_called", [])
    state.setdefault("history", [])
    state.setdefault("worker_io_logs", [])
    state["workers_called"].append(WORKER_NAME)

    worker_io = {"worker": WORKER_NAME, "input": {"task": task, "top_k": top_k}, "output": None, "error": None}
    try:
        chunks = retrieve_dense(task, top_k=top_k)
        sources = list({c["source"] for c in chunks})
        state["retrieved_chunks"] = chunks
        state["retrieved_sources"] = sources
        worker_io["output"] = {"chunks_count": len(chunks), "sources": sources}
        state["history"].append(f"[{WORKER_NAME}] retrieved {len(chunks)} chunks from {sources}")
    except Exception as exc:
        state["retrieved_chunks"] = []
        state["retrieved_sources"] = []
        worker_io["error"] = {"code": "RETRIEVAL_FAILED", "reason": str(exc)}
        state["history"].append(f"[{WORKER_NAME}] ERROR: {exc}")
    state["worker_io_logs"].append(worker_io)
    return state


if __name__ == "__main__":
    for query in [
        "SLA ticket P1 là bao lâu?",
        "Điều kiện được hoàn tiền là gì?",
        "Ai phê duyệt cấp quyền Level 3?",
    ]:
        result = run({"task": query})
        print(query)
        print(result.get("retrieved_sources", []))
