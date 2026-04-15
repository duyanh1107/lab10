# Single Agent vs Multi-Agent Comparison - Lab Day 09

## 1. Metrics Comparison

| Metric | Day 08 | Day 09 | Delta | Note |
|---|---|---|---|---|
| Retrieval completeness average | 4.00/5 (variant) | trace-based pipeline, no direct scorecard | N/A | Day 08 has direct scorecard, Day 09 has trace metrics |
| Context recall average | 5.00/5 (variant) | routing trace only | N/A | retrieval stayed strong after refactor |
| Avg confidence | N/A | 0.611 | N/A | from `eval_trace.py --analyze` |
| Avg latency | N/A | 1 ms | N/A | local worker pipeline |
| MCP usage rate | N/A | 46% | N/A | 7/15 in one 15-question run |
| Routing visibility | none | explicit `route_reason` | improved | direct debug gain |

## 2. Simple Questions

For direct SLA, FAQ, and HR lookups, Day 08 is simpler and already enough to answer correctly when retrieval is good. Day 09 adds small orchestration overhead, but the trade-off is acceptable because the trace makes it clear whether the answer came from retrieval only or from a policy/tool path.

## 3. Multi-Hop Questions

Day 09 is materially better for cross-document questions. In the 15-question trace run, policy/access cases regularly called MCP and policy analysis before synthesis, which Day 08 cannot represent explicitly. A good example is the Level 2 emergency access + P1 notification case, where Day 09 can show both retrieval and tool usage in the trace.

## 4. Abstain and Debuggability

Day 08 can abstain, but Day 09 is easier to debug because it exposes:
- `supervisor_route`
- `route_reason`
- `workers_called`
- `mcp_tools_used`
- `hitl_triggered`

That means the question changes from "why is the whole pipeline wrong?" to "which worker or route is wrong?"

## 5. Conclusion

Use Day 08 when:
- the task is mostly single-step document QA
- simplicity matters more than observability

Use Day 09 when:
- policy exceptions matter
- routing matters
- tool calls matter
- you need traceability for debugging or review
