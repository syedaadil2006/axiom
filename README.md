<div align="center">

<img src="docs/banner.svg" alt="AXIOM: Think smarter. Consume less. Prove it." width="100%">

<h1>AXIOM</h1>

**An agent skill for Claude Code, Cursor, Codex, Gemini CLI, Copilot and any Agent Skills–compatible AI.**<br>
It stops retry loops, refuses to call work "done" without a passing check, and keeps secrets out of logs, all locally.<br>
Your agent loads a ~530-token core and only the rules each task needs.

[![tests](https://github.com/syedaadil2006/axiom/actions/workflows/ci.yml/badge.svg)](https://github.com/syedaadil2006/axiom/actions/workflows/ci.yml)
[![version](https://img.shields.io/badge/version-v0.1.0-f97316)](CHANGELOG.md)
[![license](https://img.shields.io/badge/license-MIT-4c1)](LICENSE)
[![stars](https://img.shields.io/github/stars/syedaadil2006/axiom?style=flat&color=0ea5e9)](https://github.com/syedaadil2006/axiom/stargazers)
[![python](https://img.shields.io/badge/python-3.10%2B-22d3ee)](pyproject.toml)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Claude%20Code%20%7C%20Cursor%20%7C%20Codex%20%7C%20Gemini-a855f7)](#compatibility)
[![deps](https://img.shields.io/badge/runtime%20deps-0-3fb950)](pyproject.toml)

*Adaptive eXecution, Intelligence & Outcome Management. Think smarter. Consume less. Achieve more. Build responsibly.*

</div>

---

![AXIOM demo: routing, secret scan and proof-of-work, real CLI output](docs/demo.gif)

<sub>Real output from the `axiom` CLI, rendered by [docs/make_demo.py](docs/make_demo.py). The key in the demo is fake.</sub>

AXIOM is a small, model-independent protocol for AI coding agents. It is not a model. It is:

1. **AXIOM Core** (`skill/axiom/`): an Agent Skill with a ~530-token core and 7 reference files that are loaded only when the task needs them.
2. **AXIOM Engine** (`axiom_engine/`): an optional, dependency-free Python runtime with routing, budget and anti-loop guards, secret scanning, an SQLite cache and memory, proof-of-work records, impact reviews and installers.

## The problem
Agents waste context on instructions they don't need, retry the same failing command, report work as done without checking it, leak secrets into logs, and build things without asking whether they should exist. AXIOM addresses each of these with a short rule plus, where it can, a runtime check.

```mermaid
flowchart LR
  T[Task] --> R[Router] -->|simple| C[Core only]
  R -->|debug| REC[recovery.md + execution.md]
  R -->|product| PI[product-impact.md]
  R -->|secrets / deploy| SEC[security.md]
  C & REC & PI & SEC --> V[Verify] --> P[Proof record]
```

## Install
```bash
git clone https://github.com/syedaadil2006/axiom && cd axiom
pip install -e .            # Engine + `axiom` CLI (no runtime deps)
axiom install claude        # copies the skill to ~/.claude/skills/axiom
axiom install codex gemini copilot cursor --project path/to/repo
axiom doctor
```
Use `--dry-run` to preview any install or uninstall. Uninstall removes only AXIOM's own files, or the `<!-- AXIOM:BEGIN/END -->` block inside a shared file. The rest of the file is left as it was.

## Compatibility

| Host | Support | How |
|---|---|---|
| Claude Code | Native (Agent Skills) | `~/.claude/skills/axiom/`, progressive loading by the host |
| OpenAI Codex, OpenCode | Instruction-only | marked block in `AGENTS.md` + `.axiom/references/` |
| Gemini CLI | Instruction-only | marked block in `GEMINI.md` |
| GitHub Copilot | Instruction-only | marked block in `.github/copilot-instructions.md` |
| Cursor | Instruction-only | `.cursor/rules/axiom.mdc` (`alwaysApply`) |
| Anything else (Windsurf, Cline, Roo, Ollama agents, custom) | Universal fallback | `axiom install universal` writes `AXIOM.md`; paste it into the system prompt |

Only Claude Code was exercised during development, and only through the file layout the tests check. The other targets follow each host's documented instruction-file convention and have not been tested inside those hosts. Several of them now support Agent Skills natively too, so contributions that switch them to native are welcome.

## CLI (everything listed here is implemented)
| Command | Does |
|---|---|
| `axiom route "<task>"` | mode + reference files to load |
| `axiom overhead ["<task>"]` | instruction token cost, core and per route |
| `axiom install/uninstall <hosts…> [--project] [--dry-run]` | adapters |
| `axiom doctor` | environment and install status |
| `axiom security scan [path]` | secrets + prompt-injection signals (exit 1 on findings) |
| `axiom security manifest [path] [--verify m.json]` | sha256 integrity manifest |
| `axiom proof "<objective>" --check "pytest -q" [--criteria …] [--out f]` | runs checks and writes a JSON/MD evidence record. It cannot be marked `verified` unless every check passed |
| `axiom impact "<product>"` | product/social-impact review checklist |
| `axiom memory inspect/export/add/reset --yes/learning-on/learning-off` | local memory with trust levels |
| `axiom dna show/set/import` | local preference profile |

Data lives in `~/.axiom/axiom.db` (override with `AXIOM_HOME`). No network calls, no telemetry, no accounts.

## Measured results (honest)
Instruction overhead, measured with `axiom overhead` using a chars/4 estimate, not a real tokenizer:

| Load | ~tokens |
|---|---|
| Core only (simple tasks) | 527 |
| Debug route (core + recovery + execution) | 957 |
| Everything loaded | 2,209 |

So progressive loading saves about 1,250–1,680 tokens per task compared with loading every module.

**Not measured yet:** whether AXIOM improves task completion, token use or hallucination rates for a real model. That needs paired runs (same model and tasks, with and without AXIOM) under model access, which this build did not have. No such claim is made. The 20–40% figures in the original brief are research targets, not results. See ROADMAP.md.

## Security model
- The skill text is **advisory**: it shapes behaviour but enforces nothing. Enforcement comes from your host's permissions.
- The Engine's guards (budgets, loop detection, secret redaction in memory and proof records, the trust filter on recalled memory, integrity manifests) are **enforced only for code that calls them**.
- Secret and injection detection uses regex heuristics. Expect misses and false positives.
- Unverified memory is stored but never returned as trusted context.

## Known limitations
- The router is keyword-based. It misroutes unusual phrasings, though it defaults to the cheapest option.
- Token counts are estimates.
- The impact tool is a keyword-flagged checklist. The analysis still has to be done by the agent or a person.
- Not built: Nexus (dashboard, multi-agent orchestration, model routing), skill registry or manifests, model benchmarks, signed manifests. These are listed in ROADMAP.md rather than shipped as stubs.

## Development
```bash
pip install -e .[dev] && pytest -q
```
See CONTRIBUTING.md. License: MIT (see below).

### Why MIT
MIT is the shortest permissive license and the most compatible, which suits a protocol meant to be embedded anywhere. Apache-2.0 adds an explicit patent grant at the cost of more boilerplate. Switch to it if patent protection matters to you.
