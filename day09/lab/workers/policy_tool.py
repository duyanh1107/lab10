"""
Policy/tool worker for Day 09.
"""

import re

WORKER_NAME = "policy_tool_worker"


def _call_mcp_tool(tool_name: str, tool_input: dict) -> dict:
    from datetime import datetime
    from mcp_server import dispatch_tool

    try:
        output = dispatch_tool(tool_name, tool_input)
        error = output.get("error") if isinstance(output, dict) else None
        return {
            "tool": tool_name,
            "input": tool_input,
            "output": output,
            "error": error,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as exc:
        return {
            "tool": tool_name,
            "input": tool_input,
            "output": None,
            "error": {"code": "MCP_CALL_FAILED", "reason": str(exc)},
            "timestamp": datetime.now().isoformat(),
        }


def analyze_policy(task: str, chunks: list, mcp_tools_used: list) -> dict:
    task_lower = task.lower()
    sources = list({c.get("source") or c.get("metadata", {}).get("source", "unknown") for c in chunks})
    exceptions = []
    policy_version_note = ""

    if "flash sale" in task_lower:
        exceptions.append(
            {
                "type": "flash_sale_exception",
                "rule": "Đơn hàng Flash Sale không được hoàn tiền theo Điều 3.",
                "source": "policy_refund_v4.txt",
            }
        )
    if any(token in task_lower for token in ["license", "subscription", "digital", "kỹ thuật số"]):
        exceptions.append(
            {
                "type": "digital_product_exception",
                "rule": "Sản phẩm kỹ thuật số như license key hoặc subscription không được hoàn tiền.",
                "source": "policy_refund_v4.txt",
            }
        )
    if any(token in task_lower for token in ["đã kích hoạt", "đã đăng ký", "đã sử dụng"]):
        exceptions.append(
            {
                "type": "activated_product_exception",
                "rule": "Sản phẩm đã kích hoạt hoặc đăng ký tài khoản không được hoàn tiền.",
                "source": "policy_refund_v4.txt",
            }
        )
    if any(token in task_lower for token in ["31/01/2026", "trước 01/02/2026", "31/01"]):
        policy_version_note = "Đơn hàng được tạo trước ngày 01/02/2026 nên phải đối chiếu chính sách v3; tài liệu hiện có chỉ chứa v4."

    if "level 2" in task_lower and "emergency" in task_lower:
        access = _call_mcp_tool(
            "check_access_permission",
            {"access_level": 2, "requester_role": "contractor", "is_emergency": True},
        )
        mcp_tools_used.append(access)
    elif "level 3" in task_lower:
        access = _call_mcp_tool(
            "check_access_permission",
            {"access_level": 3, "requester_role": "contractor", "is_emergency": "emergency" in task_lower or "khẩn cấp" in task_lower},
        )
        mcp_tools_used.append(access)

    if any(token in task_lower for token in ["ticket", "p1", "jira"]):
        ticket = _call_mcp_tool("get_ticket_info", {"ticket_id": "P1-LATEST"})
        mcp_tools_used.append(ticket)

    approver_line = None
    for chunk in chunks:
        text = chunk.get("text", "")
        if "Line Manager" in text and "IT Security" in text:
            approver_line = text
            break

    return {
        "policy_applies": len(exceptions) == 0 and not policy_version_note,
        "policy_name": "refund_policy_v4" if "hoàn tiền" in task_lower or "refund" in task_lower else "access_control_sop",
        "exceptions_found": exceptions,
        "source": sources,
        "policy_version_note": policy_version_note,
        "approver_summary": approver_line or "",
        "explanation": "Rule-based analysis backed by local docs and MCP mock tools.",
    }


def run(state: dict) -> dict:
    task = state.get("task", "")
    state.setdefault("workers_called", [])
    state.setdefault("history", [])
    state.setdefault("mcp_tools_used", [])
    state.setdefault("worker_io_logs", [])
    state["workers_called"].append(WORKER_NAME)

    worker_io = {
        "worker": WORKER_NAME,
        "input": {"task": task, "chunks_count": len(state.get("retrieved_chunks", [])), "needs_tool": state.get("needs_tool", False)},
        "output": None,
        "error": None,
    }

    try:
        chunks = list(state.get("retrieved_chunks", []))
        if state.get("needs_tool", False) or not chunks:
            kb_result = _call_mcp_tool("search_kb", {"query": task, "top_k": 4})
            state["mcp_tools_used"].append(kb_result)
            extra_chunks = kb_result.get("output", {}).get("chunks", []) if kb_result.get("output") else []
            if extra_chunks:
                chunks = extra_chunks
                state["retrieved_chunks"] = chunks
                state["retrieved_sources"] = list({c.get("source", "unknown") for c in chunks})

        policy_result = analyze_policy(task, chunks, state["mcp_tools_used"])
        state["policy_result"] = policy_result
        worker_io["output"] = {
            "policy_applies": policy_result["policy_applies"],
            "exceptions_count": len(policy_result["exceptions_found"]),
            "mcp_calls": len(state["mcp_tools_used"]),
        }
        state["history"].append(
            f"[{WORKER_NAME}] policy_applies={policy_result['policy_applies']} exceptions={len(policy_result['exceptions_found'])}"
        )
    except Exception as exc:
        state["policy_result"] = {"error": str(exc)}
        worker_io["error"] = {"code": "POLICY_CHECK_FAILED", "reason": str(exc)}
        state["history"].append(f"[{WORKER_NAME}] ERROR: {exc}")

    state["worker_io_logs"].append(worker_io)
    return state


if __name__ == "__main__":
    samples = [
        "Khách hàng Flash Sale yêu cầu hoàn tiền vì sản phẩm lỗi.",
        "Contractor cần Level 3 emergency access để fix P1.",
    ]
    for task in samples:
        result = run({"task": task, "needs_tool": True})
        print(task)
        print(result.get("policy_result"))
