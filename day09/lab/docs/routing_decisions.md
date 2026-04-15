# Routing Decisions Log - Lab Day 09

## Decision 1

- Task: `SLA xử lý ticket P1 là bao lâu?`
- Route: `retrieval_worker`
- Reason: `knowledge retrieval keyword detected`
- Workers: `retrieval_worker -> synthesis_worker`
- Result: returns the P1 first-response and resolution timings from `sla_p1_2026.txt`

Why it makes sense: this is a direct evidence lookup with no policy exception or external tool requirement.

## Decision 2

- Task: `Khách hàng Flash Sale yêu cầu hoàn tiền vì sản phẩm lỗi được không?`
- Route: `policy_tool_worker`
- Reason: `policy/access keyword detected`
- Workers: `retrieval_worker -> policy_tool_worker -> synthesis_worker`
- MCP tools: `search_kb`
- Result: answer blocks refund because Flash Sale is an explicit exception in the refund policy

Why it makes sense: the answer depends on an exception rule, not just a factual lookup.

## Decision 3

- Task: `Contractor cần Admin Access Level 3 để khắc phục P1 khẩn cấp. Quy trình là gì?`
- Route: `policy_tool_worker`
- Reason: `policy/access keyword detected`
- Workers: `retrieval_worker -> policy_tool_worker -> synthesis_worker`
- MCP tools: `search_kb`, `check_access_permission`, `get_ticket_info`
- Result: answer states that Level 3 still needs Line Manager, IT Admin, and IT Security and has no emergency bypass

Why it makes sense: this combines access-control rules with incident context, so the policy worker should own it.

## Routing Summary

Current routing logic favors:
- retrieval for SLA, FAQ, HR, and document lookup
- policy worker for refund/access/exception questions
- human review for risky unknown error-code requests

The most important implementation choice was keeping `route_reason` short but explicit enough to tell whether the supervisor matched a policy pattern, a retrieval pattern, or a risky fallback.
