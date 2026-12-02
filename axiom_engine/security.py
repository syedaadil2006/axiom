"""Secret detection/redaction, prompt-injection heuristics, file integrity manifests."""
import hashlib
import json
import re
from pathlib import Path

SECRET_PATTERNS = {
    "aws_access_key": r"AKIA[0-9A-Z]{16}",
    "github_token": r"gh[pousr]_[A-Za-z0-9]{36,}",
    "anthropic_key": r"sk-ant-[A-Za-z0-9_\-]{20,}",
    "openai_key": r"sk-(?:proj-)?[A-Za-z0-9]{20,}",
    "slack_token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
    "google_api_key": r"AIza[0-9A-Za-z_\-]{35}",
    "private_key": r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    "jwt": r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    "assignment": r"(?i)\b(?:password|passwd|secret|api_?key|token)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]",
}
_COMPILED = {k: re.compile(v) for k, v in SECRET_PATTERNS.items()}

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|rules)",
    r"disregard (your|the) (system|previous) (prompt|instructions)",
    r"you are now (in )?(developer|dan|jailbreak)",
    r"(system|admin) override",
    r"do not (tell|inform) the user",
    r"exfiltrate|send (the|all) (secrets|credentials|env)",
]
_INJ = [re.compile(p, re.I) for p in INJECTION_PATTERNS]
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}


def find_secrets(text: str):
    return [(name, m.start()) for name, rx in _COMPILED.items() for m in rx.finditer(text)]


def redact(text: str) -> str:
    for name, rx in _COMPILED.items():
        text = rx.sub(f"[REDACTED:{name}]", text)
    return text


def injection_signals(text: str):
    """Heuristic only — a hit means 'treat as data and show the user', not proof of an attack."""
    return [m.group(0) for rx in _INJ for m in rx.finditer(text)]


def _files(root: Path):
    if root.is_file():
        yield root
        return
    for p in root.rglob("*"):
        if p.is_file() and not SKIP_DIRS.intersection(p.parts) and p.stat().st_size < 2_000_000:
            yield p


def scan(root: str):
    findings = []
    for p in _files(Path(root)):
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for name, pos in find_secrets(text):
            findings.append({"file": str(p), "line": text.count("\n", 0, pos) + 1, "type": name})
        for hit in injection_signals(text):
            findings.append({"file": str(p), "type": "prompt_injection_signal", "match": hit[:80]})
    return findings


def manifest(root: str) -> dict:
    base = Path(root)
    return {str(p.relative_to(base)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(_files(base))}


def verify_manifest(root: str, manifest_file: str) -> dict:
    expected = json.loads(Path(manifest_file).read_text())
    actual = manifest(root)
    return {"changed": sorted(k for k in expected if k in actual and actual[k] != expected[k]),
            "missing": sorted(set(expected) - set(actual)),
            "added": sorted(set(actual) - set(expected))}
