# Roadmap

Done (v0.1): Core skill with progressive loading · router · budget/anti-loop guard · secret + injection scan · integrity manifest · SQLite cache/memory/DNA · proof-of-work · impact checklist · 7 host adapters · CLI · tests · CI.

Next, in priority order:
1. **Benchmark harness with real models**: paired runs (no AXIOM / Core / Engine) on held-out tasks, reporting per-task results with confidence intervals and publishing regressions too.
2. Real tokenizer support (optional dependency) in place of the chars/4 estimate.
3. Native Agent Skills install for Codex, Gemini CLI, Copilot and OpenCode, once each is verified against current docs.
4. Skill registry: discover installed skills, validate manifests, detect overlaps.
5. Workflow learning loop: propose → benchmark → promote only when validated.
6. Nexus (optional): local dashboard, multi-agent and model routing.
