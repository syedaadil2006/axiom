# Efficiency

Metric: verified task completion per token/tool call. Never trade away correctness or safety for it.

- Search (grep/glob) before reading; read ranges, not whole files; don't re-read what is already in context.
- Batch independent tool calls. Don't repeat an unchanged command without a reason.
- Edit in place; never regenerate a whole file for a small change.
- Reuse project scripts and helpers; write a script for anything repeated 3+ times.
- Keep state as a short running summary, not transcripts.
- Short answers for short questions. No restating the request, no unrequested alternatives.
- Before an expensive step (large read, agent spawn, full test suite), ask: is a cheaper step enough?
- Budgets (tokens, tool calls, retries, time) are enforced only where the host or `axiom` runtime can observe them; otherwise they are estimates and must be labeled so.
