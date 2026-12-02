"""Proof-of-Work evidence records. A record documents claims; it does not prove them correct."""
import hashlib
import json
import platform
import subprocess
import time
import uuid
from datetime import datetime, timezone

from .security import redact

STATUSES = ("verified", "limited", "partial", "blocked", "failed", "awaiting_authorization")


def run_check(cmd: str, timeout: int = 600) -> dict:
    """Run a verification command and capture its real outcome."""
    t = time.monotonic()
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        code, out = p.returncode, (p.stdout + p.stderr)[-2000:]
    except subprocess.TimeoutExpired:
        code, out = -1, "timeout"
    return {"command": cmd, "exit_code": code, "passed": code == 0,
            "seconds": round(time.monotonic() - t, 2), "output_tail": redact(out)}


def build(objective: str, criteria: list[str], checks: list[dict], status: str | None = None,
          assumptions=(), limitations=(), modules=(), usage: dict | None = None) -> dict:
    all_passed = bool(checks) and all(c["passed"] for c in checks)
    if status is None:
        # never auto-claim "verified" without at least one passing check
        status = "verified" if all_passed else ("failed" if checks else "limited")
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    if status == "verified" and not all_passed:
        raise ValueError("cannot mark verified: no checks or a check failed")
    rec = {
        "id": str(uuid.uuid4()), "created": datetime.now(timezone.utc).isoformat(),
        "objective": redact(objective), "acceptance_criteria": list(criteria),
        "activated_modules": list(modules), "checks": checks, "assumptions": list(assumptions),
        "limitations": list(limitations), "usage": usage or {"note": "not reported"},
        "environment": {"python": platform.python_version(), "os": platform.platform()},
        "status": status,
    }
    rec["sha256"] = hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest()
    return rec


def to_markdown(rec: dict) -> str:
    lines = [f"# Proof of work - {rec['status'].upper()}", "", f"**Objective:** {rec['objective']}", f"**Created:** {rec['created']}", ""]
    if rec["acceptance_criteria"]:
        lines += ["## Acceptance criteria", *[f"- {c}" for c in rec["acceptance_criteria"]], ""]
    lines += ["## Checks"] + ([f"- {'PASS' if c['passed'] else 'FAIL'} `{c['command']}` ({c['seconds']}s)" for c in rec["checks"]] or ["- none run"])
    for k in ("assumptions", "limitations"):
        if rec[k]:
            lines += ["", f"## {k.title()}", *[f"- {x}" for x in rec[k]]]
    lines += ["", f"Record hash: `{rec['sha256']}` (integrity only, not correctness)"]
    return "\n".join(lines)
