"""axiom command-line interface. Only implemented commands are exposed."""
import argparse
import json
import sys
from pathlib import Path

from . import __version__, impact, install, proof, security
from .guard import estimate_tokens
from .router import route
from .store import Store, home


def _out(obj, as_json):
    print(json.dumps(obj, indent=2) if as_json or not isinstance(obj, str) else obj)


def cmd_route(a):
    _out(route(a.task).as_dict(), True)


def cmd_install(a):
    for h in a.hosts:
        for line in install.install(h, a.project, a.dry_run):
            print(("[dry-run] " if a.dry_run else "") + line)


def cmd_uninstall(a):
    for h in a.hosts:
        for line in install.uninstall(h, a.project, a.dry_run):
            print(("[dry-run] " if a.dry_run else "") + line)


def cmd_doctor(a):
    skill = install.SKILL_SRC / "SKILL.md"
    report = {"version": __version__, "python": sys.version.split()[0], "skill_found": skill.exists(),
              "data_dir": str(home()), "installed": install.detect(a.project)}
    if skill.exists():
        report["core_tokens_estimate"] = estimate_tokens(skill.read_text(encoding="utf-8"))
    _out(report, True)


def cmd_overhead(a):
    """Measure instruction payload per route (chars/4 estimate)."""
    core = estimate_tokens((install.SKILL_SRC / "SKILL.md").read_text(encoding="utf-8"))
    refs = {p.stem: estimate_tokens(p.read_text(encoding="utf-8")) for p in sorted((install.SKILL_SRC / "references").glob("*.md"))}
    res = {"method": "chars/4 estimate", "core": core, "references": refs, "all_loaded": core + sum(refs.values())}
    if a.task:
        r = route(a.task)
        res["task"] = {**r.as_dict(), "tokens": core + sum(refs[x] for x in r.references)}
    _out(res, True)


def cmd_scan(a):
    f = security.scan(a.path)
    _out(f, True)
    return 1 if f else 0


def cmd_manifest(a):
    if a.verify:
        r = security.verify_manifest(a.path, a.verify)
        _out(r, True)
        return 1 if any(r.values()) else 0
    _out(security.manifest(a.path), True)


def cmd_impact(a):
    r = impact.assess(a.description)
    _out(r if a.json else impact.to_markdown(r), a.json)


def cmd_proof(a):
    checks = [proof.run_check(c) for c in a.check]
    rec = proof.build(a.objective, a.criteria, checks, a.status, a.assume, a.limit)
    if a.out:
        Path(a.out).with_suffix(".json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
        Path(a.out).with_suffix(".md").write_text(proof.to_markdown(rec), encoding="utf-8")
    _out(rec if a.json else proof.to_markdown(rec), a.json)
    return 0 if rec["status"] == "verified" else 1


def cmd_memory(a):
    s = Store()
    if a.action == "inspect":
        _out(s.recall(trusted_only=False), True)
    elif a.action == "export":
        _out(s.export(), True)
    elif a.action == "add":
        if not a.content.strip():
            print("error: memory add needs --content", file=sys.stderr)
            return 2
        _out({"id": s.remember(a.kind, a.content, "cli", a.trust)}, True)
    elif a.action == "reset":
        if not a.yes:
            print("refusing: add --yes to delete stored memory/cache/dna")
            return 1
        s.reset(a.what)
        print(f"reset {a.what}")
    elif a.action in ("learning-on", "learning-off"):
        s.set_setting("learning", a.action.split("-")[1])
        print(a.action)


def cmd_dna(a):
    s = Store()
    if a.action == "show":
        _out(s.dna(), True)
    elif a.action == "set":
        if not a.key or a.value is None:
            print("error: usage: axiom dna set KEY VALUE", file=sys.stderr)
            return 2
        s.dna_set(a.key, a.value)
        print(f"{a.key} = {a.value}")
    elif a.action == "import":
        if not a.key:
            print("error: usage: axiom dna import FILE.json", file=sys.stderr)
            return 2
        try:
            data = json.loads(Path(a.key).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"error: cannot read {a.key}: {e}", file=sys.stderr)
            return 2
        if not isinstance(data, dict):
            print("error: DNA file must be a JSON object", file=sys.stderr)
            return 2
        s.dna_import(data)
        print("imported")


def main(argv=None):
    p = argparse.ArgumentParser(prog="axiom", description="AXIOM — adaptive execution protocol for AI agents")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("route", help="show mode + reference modules for a task")
    s.add_argument("task")
    s.set_defaults(f=cmd_route)

    for name, fn in (("install", cmd_install), ("uninstall", cmd_uninstall)):
        s = sub.add_parser(name, help=f"{name} AXIOM Core for hosts")
        s.add_argument("hosts", nargs="+", choices=list(install.HOSTS))
        s.add_argument("--project", default=".")
        s.add_argument("--dry-run", action="store_true")
        s.set_defaults(f=fn)

    s = sub.add_parser("doctor", help="check installation and environment")
    s.add_argument("--project", default=".")
    s.set_defaults(f=cmd_doctor)

    s = sub.add_parser("overhead", help="measure instruction token overhead")
    s.add_argument("task", nargs="?")
    s.set_defaults(f=cmd_overhead)

    s = sub.add_parser("security", help="security tools")
    ss = s.add_subparsers(dest="sub", required=True)
    x = ss.add_parser("scan", help="find secrets and prompt-injection signals")
    x.add_argument("path", nargs="?", default=".")
    x.set_defaults(f=cmd_scan)
    x = ss.add_parser("manifest", help="print or verify sha256 integrity manifest")
    x.add_argument("path", nargs="?", default=".")
    x.add_argument("--verify", metavar="MANIFEST_JSON")
    x.set_defaults(f=cmd_manifest)

    s = sub.add_parser("impact", help="product/social impact review scaffold")
    s.add_argument("description")
    s.add_argument("--json", action="store_true")
    s.set_defaults(f=cmd_impact)

    s = sub.add_parser("proof", help="run checks and write a proof-of-work record")
    s.add_argument("objective")
    s.add_argument("--check", action="append", default=[], help="verification command (repeatable)")
    s.add_argument("--criteria", action="append", default=[])
    s.add_argument("--assume", action="append", default=[])
    s.add_argument("--limit", action="append", default=[], help="known limitation")
    s.add_argument("--status", choices=proof.STATUSES)
    s.add_argument("--out", help="write <out>.json and <out>.md")
    s.add_argument("--json", action="store_true")
    s.set_defaults(f=cmd_proof)

    s = sub.add_parser("memory", help="local workflow memory")
    s.add_argument("action", choices=["inspect", "export", "add", "reset", "learning-on", "learning-off"])
    s.add_argument("--kind", default="note")
    s.add_argument("--content", default="")
    s.add_argument("--trust", default="user", choices=["unverified", "user", "verified"])
    s.add_argument("--what", default="all", choices=["all", "cache", "memory", "dna"])
    s.add_argument("--yes", action="store_true")
    s.set_defaults(f=cmd_memory)

    s = sub.add_parser("dna", help="personal preference profile (local)")
    s.add_argument("action", choices=["show", "set", "import"])
    s.add_argument("key", nargs="?", help="key for set, file path for import")
    s.add_argument("value", nargs="?")
    s.set_defaults(f=cmd_dna)

    a = p.parse_args(argv)
    return a.f(a) or 0


if __name__ == "__main__":
    sys.exit(main())
