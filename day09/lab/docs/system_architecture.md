# System Architecture - Lab Day 09

## 1. Overview

The system uses the Supervisor-Worker pattern. The supervisor classifies each task, sends retrieval-heavy questions to the retrieval worker, sends policy/access questions to the policy worker, and always finishes with a grounded synthesis worker.

## 2. Pipeline

```text
User request
  -> Supervisor
  -> retrieval_worker or policy_tool_worker
  -> synthesis_worker
  -> final answer + trace
```

Policy questions may also call MCP mock tools:
- `search_kb`
- `get_ticket_info`
- `check_access_permission`
- `create_ticket`

## 3. Component Roles

| Component | Responsibility |
|---|---|
| `graph.py` | route decision, risk flags, trace envelope |
| `workers/retrieval.py` | retrieve local evidence chunks |
| `workers/policy_tool.py` | detect exceptions, temporal notes, MCP tool calls |
| `workers/synthesis.py` | produce short grounded answer with citations |
| `mcp_server.py` | expose external-like capabilities through a stable tool interface |

## 4. Shared State

Important fields in `AgentState`:
- `task`
- `supervisor_route`
- `route_reason`
- `risk_high`
- `needs_tool`
- `retrieved_chunks`
- `retrieved_sources`
- `policy_result`
- `mcp_tools_used`
- `final_answer`
- `confidence`
- `history`
- `worker_io_logs`

## 5. Why This Is Better Than Day 08

| Topic | Day 08 | Day 09 |
|---|---|---|
| Routing visibility | implicit | explicit `route_reason` |
| Debugging | inspect one big pipeline | inspect each worker separately |
| MCP/tool extension | hard-coded | add new tool behind `dispatch_tool()` |
| Policy logic | mixed into retrieval/generation | isolated in its own worker |

## 6. Known Limits

1. Routing is still keyword-based, not classifier-based.
2. Retrieval is lexical and local, so semantic recall is limited.
3. Multi-hop reasoning is mostly template/rule-driven rather than true compositional planning.
