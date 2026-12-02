"""Install/uninstall AXIOM Core into agent hosts. Touches only AXIOM-owned files or a marked block in shared files."""
import re
import shutil
from pathlib import Path

SKILL_SRC = Path(__file__).resolve().parent.parent / "skill" / "axiom"
BEGIN, END = "<!-- AXIOM:BEGIN -->", "<!-- AXIOM:END -->"

# host -> (kind, target). kind: "skill" = copy skill dir (native Agent Skills);
# "block" = marked block in a shared instruction file; "file" = AXIOM-owned file.
HOSTS = {
    "claude": ("skill", "~/.claude/skills/axiom"),
    "codex": ("block", "AGENTS.md"),
    "opencode": ("block", "AGENTS.md"),
    "gemini": ("block", "GEMINI.md"),
    "copilot": ("block", ".github/copilot-instructions.md"),
    "cursor": ("file", ".cursor/rules/axiom.mdc"),
    "universal": ("file", "AXIOM.md"),
}


def core_text() -> str:
    body = (SKILL_SRC / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2].strip()
    return body.replace("`references/", "`.axiom/references/")


def _target(host, project: Path) -> Path:
    t = HOSTS[host][1]
    return Path(t).expanduser() if t.startswith("~") else project / t


def install(host: str, project: str = ".", dry_run: bool = False) -> list[str]:
    kind, _ = HOSTS[host]
    proj = Path(project).resolve()
    tgt = _target(host, proj)
    actions = []
    if kind == "skill":
        actions.append(f"copy {SKILL_SRC} -> {tgt}")
        if not dry_run:
            shutil.copytree(SKILL_SRC, tgt, dirs_exist_ok=True)
        return actions
    refs = proj / ".axiom" / "references"
    actions.append(f"copy references -> {refs}")
    if not dry_run:
        shutil.copytree(SKILL_SRC / "references", refs, dirs_exist_ok=True)
    text = core_text()
    if kind == "file":
        if host == "cursor":
            text = "---\ndescription: AXIOM adaptive execution protocol\nalwaysApply: true\n---\n\n" + text
        actions.append(f"write {tgt}")
        if not dry_run:
            tgt.parent.mkdir(parents=True, exist_ok=True)
            tgt.write_text(text + "\n", encoding="utf-8")
    else:
        block = f"{BEGIN}\n{text}\n{END}"
        old = tgt.read_text(encoding="utf-8") if tgt.exists() else ""
        new = _strip_block(old)
        new = (new.rstrip() + "\n\n" if new.strip() else "") + block + "\n"
        actions.append(f"{'update' if old else 'create'} marked block in {tgt}")
        if not dry_run:
            tgt.parent.mkdir(parents=True, exist_ok=True)
            tgt.write_text(new, encoding="utf-8")
    return actions


def _strip_block(text: str) -> str:
    return re.sub(rf"\n*{re.escape(BEGIN)}.*?{re.escape(END)}\n?", "\n", text, flags=re.S).strip("\n") + ("\n" if text.strip() else "")


def uninstall(host: str, project: str = ".", dry_run: bool = False) -> list[str]:
    kind, _ = HOSTS[host]
    proj = Path(project).resolve()
    tgt = _target(host, proj)
    actions = []
    if not tgt.exists():
        return [f"nothing at {tgt}"]
    if kind in ("skill", "file"):
        actions.append(f"remove {tgt}")
        if not dry_run:
            shutil.rmtree(tgt) if tgt.is_dir() else tgt.unlink()
    else:
        rest = _strip_block(tgt.read_text(encoding="utf-8"))
        actions.append(f"remove marked block from {tgt}" + ("" if rest.strip() else " (file now empty, deleted)"))
        if not dry_run:
            tgt.write_text(rest, encoding="utf-8") if rest.strip() else tgt.unlink()
    # shared references stay while any other project-level host still uses them
    return actions


def detect(project: str = ".") -> dict:
    proj = Path(project).resolve()
    return {h: _target(h, proj).exists() and (HOSTS[h][0] != "block" or BEGIN in _target(h, proj).read_text(encoding="utf-8"))
            for h in HOSTS}
