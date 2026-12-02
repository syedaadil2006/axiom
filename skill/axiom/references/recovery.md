# Recovery

1. Reproduce. No reproduction → gather evidence (logs, versions, inputs) before changing code.
2. Find the root cause: bisect, minimize the input, compare a working vs failing case. Correlation is not cause.
3. Fix once, in the shared place; grep every caller.
4. Re-run the failing check and the nearby tests.

Anti-loop:
- Fingerprint each attempt as (action, error signature). The same fingerprint twice = stop and switch strategy: narrow the problem, read more evidence, simplify, or try a different approach.
- Budget: at most 3 attempts per step in total; the runtime guard stops at the 2nd identical failure. When exhausted, report what was tried, the evidence, and the best hypothesis.
- Retry unchanged commands only for transient failures (network, lock, timeout).
