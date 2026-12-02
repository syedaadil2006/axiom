"""Structured product/social-impact report scaffold. Flags dimensions by keyword; never invents scores."""
import re

DIMENSIONS = {
    "privacy": r"data|track|location|camera|microphone|biometric|health|personal|profile|surveil",
    "psychological": r"feed|engag|streak|notification|social|game|addict|dating|teen",
    "ethical/fairness": r"hire|hiring|loan|credit|score|rank|predict|police|insurance|moderat",
    "misuse": r"ai|generat|scrap|automat|bot|deepfake|voice|face|anonymous",
    "economic": r"replace|automat|pricing|subscription|marketplace|gig|worker|job",
    "environmental": r"gpu|train|model|blockchain|crypto|mining|hardware|device",
    "accessibility": r"app|web|interface|ui|device|voice",
    "legal (needs qualified review)": r"health|medical|finance|payment|child|kid|minor|biometric|eu|gdpr|hipaa",
    "safety-critical": r"medical|vehicle|drone|infrastructure|power grid|weapon|diagnos",
}
QUESTIONS = ["What problem does it solve, for whom, and how do they solve it today?",
             "Does a simpler or existing solution already work?",
             "What is the smallest experiment that would prove value?",
             "Who benefits, who could be harmed, who pays, who controls the data, who is excluded, who is accountable?"]
SCENARIOS = ["Adoption grows from 100 to 1M users", "A malicious user tries to misuse it", "It makes a wrong decision",
             "Sensitive data is breached", "The maintainer shuts down", "Users become over-dependent"]


def assess(description: str) -> dict:
    d = description.lower()
    flagged = [k for k, pat in DIMENSIONS.items() if re.search(rf"\b(?:{pat})", d)]
    return {"description": description, "flagged_dimensions": flagged, "questions": QUESTIONS, "scenarios": SCENARIOS,
            "note": "Keyword-flagged checklist, not an evaluation. Fill in with evidence; no scores without data."}


def to_markdown(r: dict) -> str:
    out = ["# Impact review", "", f"**Product:** {r['description']}", "", "## Validate first", *[f"- [ ] {q}" for q in r["questions"]],
           "", "## Dimensions flagged for review"]
    out += [f"- [ ] **{d}** — benefit: … / risk: … / mitigation: … / evidence: …" for d in r["flagged_dimensions"]] or ["- none flagged by keywords; still review privacy, misuse, accessibility"]
    out += ["", "## Scenarios (hypothetical)", *[f"- [ ] {s}: consequence … / who is hit … / mitigation …" for s in r["scenarios"]],
            "", "## Safer alternative design", "…", "", "## Open questions / evidence quality", "…", "", f"_{r['note']}_"]
    return "\n".join(out)
