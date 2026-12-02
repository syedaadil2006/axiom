"""Resource budget and anti-loop guard. Tracks only what the caller reports; token counts are estimates unless supplied."""
import hashlib
import re
import time
from dataclasses import dataclass, field


def estimate_tokens(text: str) -> int:
    # shortcut: ~4 chars/token heuristic, labeled "estimate"; plug a real tokenizer if exact counts matter.
    return max(1, (len(text) + 3) // 4) if text else 0


def error_signature(error: str) -> str:
    """Normalize an error so the same failure with different numbers/paths/addresses matches."""
    e = re.sub(r"0x[0-9a-f]+", "<hex>", error.lower())
    e = re.sub(r"(/|[a-z]:\\)[^\s'\"]+", "<path>", e)
    e = re.sub(r"\d+", "<n>", e)
    return hashlib.sha256(e.strip().encode()).hexdigest()[:16]


class BudgetExceeded(Exception):
    pass


class LoopDetected(Exception):
    pass


@dataclass
class Guard:
    max_tokens: int | None = None
    max_tool_calls: int | None = None
    max_retries_per_action: int = 3
    max_seconds: float | None = None
    tokens: int = 0
    tool_calls: int = 0
    started: float = field(default_factory=time.monotonic)
    _seen: dict = field(default_factory=dict)  # fingerprint -> count
    _calls: set = field(default_factory=set)

    def add_tokens(self, n: int):
        self.tokens += n
        if self.max_tokens is not None and self.tokens > self.max_tokens:
            raise BudgetExceeded(f"tokens {self.tokens} > {self.max_tokens}")

    def tool_call(self, name: str, args: str = "", state: str = "") -> bool:
        """Register a call. Returns False if an identical call already ran against the same state (duplicate)."""
        self.tool_calls += 1
        if self.max_tool_calls is not None and self.tool_calls > self.max_tool_calls:
            raise BudgetExceeded(f"tool calls {self.tool_calls} > {self.max_tool_calls}")
        if self.max_seconds is not None and time.monotonic() - self.started > self.max_seconds:
            raise BudgetExceeded("time budget exhausted")
        key = hashlib.sha256(f"{name}\0{args}\0{state}".encode()).hexdigest()
        dup = key in self._calls
        self._calls.add(key)
        return not dup

    def failure(self, action: str, error: str):
        """Record a failed attempt. Raises LoopDetected once the same action+error repeats past the retry budget."""
        fp = f"{action}:{error_signature(error)}"
        self._seen[fp] = self._seen.get(fp, 0) + 1
        if self._seen[fp] >= self.max_retries_per_action:
            raise LoopDetected(f"'{action}' failed {self._seen[fp]}x with the same error; change strategy")
        return self._seen[fp]

    def summary(self):
        return {"tokens_estimate": self.tokens, "tool_calls": self.tool_calls,
                "seconds": round(time.monotonic() - self.started, 3), "repeated_failures": {k: v for k, v in self._seen.items() if v > 1}}
