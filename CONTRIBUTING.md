# Contributing
- Run `pytest -q` and `axiom security scan skill` before opening a PR.
- Keep the core skill within 300–800 tokens (a test enforces this).
- No runtime dependencies in `axiom_engine` without a strong reason.
- Never add benchmark numbers that the repo's own harness cannot reproduce.
