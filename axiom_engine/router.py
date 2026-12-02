"""Deterministic task router: picks the cheapest mode and the minimum set of reference modules."""
import re
from dataclasses import dataclass, field

# (category, pattern, mode, references) — first match by priority order wins; extras are unioned.
RULES = [
    ("security", r"\b(secret|password|(?:auth|access|bearer|api|github|jwt|leaked|session) tokens?|api key|auth|vulnerab|injection|exploit|cve|encrypt|deploy|credential)", "security", ["security"]),
    ("product", r"\b(startup|product|invent|business idea|app idea|platform for|launch|market)", "responsible-innovation", ["product-impact"]),
    ("debug", r"\b(bug|error|fail|crash|exception|traceback|broken|fix|debug|not working)", "recovery", ["recovery", "execution"]),
    ("architecture", r"\b(architect|design (a|the) system|large app|microservice|scal|full[- ]stack|build (an?|the) (app|application|system|platform))", "deep", ["execution", "security"]),
    ("research", r"\b(research|compare|evidence|paper|sources?|is it true|cite|study)", "research", ["verification"]),
    ("code", r"\b(code|function|class|refactor|implement|script|test|module|endpoint|api|bug|repo)", "balanced", ["execution"]),
    ("orchestration", r"\b(agents?|skills?|plugins?|delegate|orchestrat|multi-agent)", "balanced", ["orchestration"]),
    ("efficiency", r"\b(tokens?|context window|too slow|cost|large repo|optimi[sz]e)", "eco", ["efficiency"]),
]
MODE_COST = {"instant": 0, "eco": 1, "balanced": 2, "research": 3, "recovery": 3, "security": 3, "deep": 4, "responsible-innovation": 4}


@dataclass
class Route:
    categories: list = field(default_factory=list)
    mode: str = "instant"
    references: list = field(default_factory=list)

    def as_dict(self):
        return {"mode": self.mode, "categories": self.categories, "references": [f"references/{r}.md" for r in self.references]}


def route(task: str) -> Route:
    text = task.lower()
    r = Route()
    for cat, pat, mode, refs in RULES:
        if re.search(pat, text):
            r.categories.append(cat)
            for ref in refs:
                if ref not in r.references:
                    r.references.append(ref)
            if MODE_COST[mode] > MODE_COST[r.mode]:
                r.mode = mode
    if not r.categories:
        r.categories = ["simple"]
    return r
