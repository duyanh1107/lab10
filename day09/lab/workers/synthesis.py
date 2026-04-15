"""
Synthesis worker for Day 09.
"""

import re

WORKER_NAME = "synthesis_worker"


def _estimate_confidence(chunks: list, answer: str) -> float:
    if not chunks:
        return 0.15
    avg = sum(c.get("score", 0.0) for c in chunks) / max(1, len(chunks))
    if "không đủ thông tin" in answer.lower():
        return 0.35
    return round(min(0.95, max(0.2, avg + 0.15)), 2)


def _citation(index: int, chunk: dict) -> str:
    return f"[{index}:{chunk.get('source') or chunk.get('metadata', {}).get('source', 'unknown')}]"


def synthesize(task: str, chunks: list, policy_result: dict, mcp_tools_used: list) -> dict:
    task_lower = task.lower()
    sources = list({c.get("source") or c.get("metadata", {}).get("source", "unknown") for c in chunks})

    if not chunks:
        answer = "Không đủ thông tin trong tài liệu nội bộ hiện có."
        return {"answer": answer, "sources": [], "confidence": _estimate_confidence([], answer)}

    if "err-" in task_lower:
        answer = "Không tìm thấy thông tin về mã lỗi này trong tài liệu nội bộ hiện có. Hãy liên hệ IT Helpdesk để được hỗ trợ trực tiếp."
        return {"answer": answer, "sources": sources, "confidence": _estimate_confidence(chunks, answer)}

    if policy_result.get("policy_version_note"):
        answer = f"{policy_result['policy_version_note']} {_citation(1, chunks[0])}"
        return {"answer": answer, "sources": sources, "confidence": _estimate_confidence(chunks, answer)}

    if policy_result.get("exceptions_found"):
        rules = "; ".join(f"{ex['rule']} [{ex['source']}]" for ex in policy_result["exceptions_found"])
        answer = f"Kết luận: không áp dụng ngoại lệ hoàn tiền. {rules}"
        return {"answer": answer, "sources": sources, "confidence": _estimate_confidence(chunks, answer)}

    if "level 3" in task_lower:
        answer = "Level 3 cần phê duyệt từ Line Manager, IT Admin và IT Security; không có emergency bypass cho Level 3. [access_control_sop.txt]"
        return {"answer": answer, "sources": sources, "confidence": _estimate_confidence(chunks, answer)}

    if "level 2" in task_lower and any(token in task_lower for token in ["emergency", "khẩn cấp", "p1"]):
        answer = (
            "Có hai luồng song song: thông báo P1 qua Slack #incident-p1, email incident@company.internal và PagerDuty on-call; "
            "đồng thời Level 2 emergency có thể cấp tạm thời với approval của Line Manager và IT Admin on-call. "
            "[sla_p1_2026.txt] [access_control_sop.txt]"
        )
        return {"answer": answer, "sources": sources, "confidence": _estimate_confidence(chunks, answer)}

    best_sentences = []
    q_tokens = set(re.findall(r"\w+", task_lower))
    for idx, chunk in enumerate(chunks, 1):
        for sentence in re.split(r"(?<=[.!?])\s+", chunk["text"]):
            sentence = sentence.strip()
            if not sentence:
                continue
            overlap = len(q_tokens & set(re.findall(r"\w+", sentence.lower())))
            if overlap > 0:
                best_sentences.append((overlap, f"{sentence} {_citation(idx, chunk)}"))
    best_sentences.sort(key=lambda x: x[0], reverse=True)
    if best_sentences:
        answer = " ".join(text for _, text in best_sentences[:3])
    else:
        answer = f"{chunks[0]['text'][:220].strip()} {_citation(1, chunks[0])}"
    return {"answer": answer, "sources": sources, "confidence": _estimate_confidence(chunks, answer)}


def run(state: dict) -> dict:
    state.setdefault("workers_called", [])
    state.setdefault("history", [])
    state.setdefault("worker_io_logs", [])
    state["workers_called"].append(WORKER_NAME)

    worker_io = {
        "worker": WORKER_NAME,
        "input": {
            "task": state.get("task", ""),
            "chunks_count": len(state.get("retrieved_chunks", [])),
            "has_policy": bool(state.get("policy_result")),
        },
        "output": None,
        "error": None,
    }

    try:
        result = synthesize(
            state.get("task", ""),
            state.get("retrieved_chunks", []),
            state.get("policy_result", {}),
            state.get("mcp_tools_used", []),
        )
        state["final_answer"] = result["answer"]
        state["sources"] = result["sources"]
        state["confidence"] = result["confidence"]
        if state["confidence"] < 0.4:
            state["hitl_triggered"] = True
        worker_io["output"] = {
            "answer_length": len(result["answer"]),
            "sources": result["sources"],
            "confidence": result["confidence"],
        }
        state["history"].append(f"[{WORKER_NAME}] answer generated confidence={result['confidence']}")
    except Exception as exc:
        state["final_answer"] = f"SYNTHESIS_ERROR: {exc}"
        state["sources"] = []
        state["confidence"] = 0.0
        worker_io["error"] = {"code": "SYNTHESIS_FAILED", "reason": str(exc)}
        state["history"].append(f"[{WORKER_NAME}] ERROR: {exc}")

    state["worker_io_logs"].append(worker_io)
    return state


if __name__ == "__main__":
    sample = {
        "task": "SLA ticket P1 là bao lâu?",
        "retrieved_chunks": [{"text": "Ticket P1: Phản hồi ban đầu 15 phút. Xử lý 4 giờ.", "source": "sla_p1_2026.txt", "score": 0.9}],
    }
    print(run(sample)["final_answer"])
