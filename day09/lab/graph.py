"""
Day 09 supervisor-worker graph.
"""

import json
import os
import sys
import time
from datetime import datetime
from typing import Literal, Optional, TypedDict

from workers.policy_tool import run as policy_tool_run
from workers.retrieval import run as retrieval_run
from workers.synthesis import run as synthesis_run

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


class AgentState(TypedDict):
    task: str
    route_reason: str
    risk_high: bool
    needs_tool: bool
    hitl_triggered: bool
    retrieved_chunks: list
    retrieved_sources: list
    policy_result: dict
    mcp_tools_used: list
    final_answer: str
    sources: list
    confidence: float
    history: list
    workers_called: list
    worker_io_logs: list
    supervisor_route: str
    latency_ms: Optional[int]
    run_id: str


def make_initial_state(task: str) -> AgentState:
    return {
        "task": task,
        "route_reason": "",
        "risk_high": False,
        "needs_tool": False,
        "hitl_triggered": False,
        "retrieved_chunks": [],
        "retrieved_sources": [],
        "policy_result": {},
        "mcp_tools_used": [],
        "final_answer": "",
        "sources": [],
        "confidence": 0.0,
        "history": [],
        "workers_called": [],
        "worker_io_logs": [],
        "supervisor_route": "",
        "latency_ms": None,
        "run_id": f"run_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
    }


def supervisor_node(state: AgentState) -> AgentState:
    task = state["task"].lower()
    policy_keywords = ["hoàn tiền", "refund", "flash sale", "license", "subscription", "cấp quyền", "access", "level 2", "level 3"]
    retrieval_keywords = ["p1", "sla", "ticket", "escalation", "remote", "faq", "nghỉ phép"]
    risk_keywords = ["emergency", "khẩn cấp", "2am", "err-", "contractor", "vip"]

    route = "retrieval_worker"
    reasons = []
    if any(keyword in task for keyword in policy_keywords):
        route = "policy_tool_worker"
        reasons.append("policy/access keyword detected")
    elif any(keyword in task for keyword in retrieval_keywords):
        route = "retrieval_worker"
        reasons.append("knowledge retrieval keyword detected")
    else:
        reasons.append("default retrieval fallback")

    risk_high = any(keyword in task for keyword in risk_keywords)
    needs_tool = route == "policy_tool_worker" or "ticket" in task or "p1" in task

    if "err-" in task and "xử lý" in task:
        route = "human_review"
        reasons = ["unknown error code plus recovery request"]
        risk_high = True

    state["supervisor_route"] = route
    state["route_reason"] = " | ".join(reasons)
    state["risk_high"] = risk_high
    state["needs_tool"] = needs_tool
    state["history"].append(f"[supervisor] route={route} reason={state['route_reason']}")
    return state


def route_decision(state: AgentState) -> Literal["retrieval_worker", "policy_tool_worker", "human_review"]:
    return state.get("supervisor_route", "retrieval_worker")  # type: ignore


def human_review_node(state: AgentState) -> AgentState:
    state["hitl_triggered"] = True
    state["workers_called"].append("human_review")
    state["history"].append("[human_review] auto-approved in lab mode")
    state["supervisor_route"] = "retrieval_worker"
    state["route_reason"] += " | fallback to retrieval after human review"
    return state


def retrieval_worker_node(state: AgentState) -> AgentState:
    return retrieval_run(state)


def policy_tool_worker_node(state: AgentState) -> AgentState:
    return policy_tool_run(state)


def synthesis_worker_node(state: AgentState) -> AgentState:
    return synthesis_run(state)


def build_graph():
    def run(state: AgentState) -> AgentState:
        start = time.time()
        state = supervisor_node(state)
        route = route_decision(state)

        if route == "human_review":
            state = human_review_node(state)
            state = retrieval_worker_node(state)
        elif route == "policy_tool_worker":
            if not state["retrieved_chunks"]:
                state = retrieval_worker_node(state)
            state = policy_tool_worker_node(state)
        else:
            state = retrieval_worker_node(state)

        state = synthesis_worker_node(state)
        state["latency_ms"] = int((time.time() - start) * 1000)
        state["history"].append(f"[graph] completed in {state['latency_ms']}ms")
        return state

    return run


_graph = build_graph()


def run_graph(task: str) -> AgentState:
    return _graph(make_initial_state(task))


def save_trace(state: AgentState, output_dir: str = "./artifacts/traces") -> str:
    os.makedirs(output_dir, exist_ok=True)
    filename = f"{output_dir}/{state['run_id']}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    return filename


if __name__ == "__main__":
    test_queries = [
        "SLA xử lý ticket P1 là bao lâu?",
        "Khách hàng Flash Sale yêu cầu hoàn tiền vì sản phẩm lỗi được không?",
        "Contractor cần Admin Access Level 3 để khắc phục P1 khẩn cấp. Quy trình là gì?",
    ]
    for query in test_queries:
        result = run_graph(query)
        print(query)
        print(result["supervisor_route"], result["confidence"], result["sources"])
