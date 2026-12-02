"""Local SQLite store: verified-result cache, workflow memory with provenance, AXIOM DNA profile."""
import hashlib
import json
import os
import sqlite3
import time
from pathlib import Path

from .security import redact

SCHEMA_VERSION = 1
TRUST = ("unverified", "user", "verified")


def home() -> Path:
    return Path(os.environ.get("AXIOM_HOME", Path.home() / ".axiom"))


class Store:
    def __init__(self, path: str | None = None):
        p = Path(path) if path else home() / "axiom.db"
        p.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(p)
        self._migrate()

    def _migrate(self):
        v = self.db.execute("PRAGMA user_version").fetchone()[0]
        if v < 1:
            self.db.executescript("""
            CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY, value TEXT, deps TEXT, created REAL);
            CREATE TABLE IF NOT EXISTS memory(id INTEGER PRIMARY KEY, kind TEXT, content TEXT, source TEXT,
                trust TEXT, outcome TEXT, created REAL);
            CREATE TABLE IF NOT EXISTS dna(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
            """)
        # future migrations: `if v < 2: ...` — never drop user data
        self.db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        self.db.commit()

    # ---- cache: entries are invalidated when any dependency file changes
    @staticmethod
    def _deps_hash(deps):
        h = hashlib.sha256()
        for d in sorted(deps):
            p = Path(d)
            h.update(d.encode() + (p.read_bytes() if p.exists() else b"<missing>"))
        return h.hexdigest()

    def cache_put(self, key: str, value, deps=()):
        self.db.execute("REPLACE INTO cache VALUES(?,?,?,?)",
                        (key, json.dumps(value), json.dumps([list(deps), self._deps_hash(deps)]), time.time()))
        self.db.commit()

    def cache_get(self, key: str):
        row = self.db.execute("SELECT value, deps FROM cache WHERE key=?", (key,)).fetchone()
        if not row:
            return None
        deps, digest = json.loads(row[1])
        if self._deps_hash(deps) != digest:
            self.db.execute("DELETE FROM cache WHERE key=?", (key,))
            self.db.commit()
            return None
        return json.loads(row[0])

    # ---- workflow memory
    def learning_enabled(self):
        row = self.db.execute("SELECT value FROM settings WHERE key='learning'").fetchone()
        return row is None or row[0] == "on"

    def set_setting(self, key, value):
        self.db.execute("REPLACE INTO settings VALUES(?,?)", (key, value))
        self.db.commit()

    def remember(self, kind: str, content: str, source: str, trust: str = "unverified", outcome: str = ""):
        if trust not in TRUST:
            raise ValueError(f"trust must be one of {TRUST}")
        if not self.learning_enabled():
            return None
        cur = self.db.execute("INSERT INTO memory(kind,content,source,trust,outcome,created) VALUES(?,?,?,?,?,?)",
                              (kind, redact(content), source, trust, outcome, time.time()))
        self.db.commit()
        return cur.lastrowid

    def recall(self, kind: str | None = None, trusted_only: bool = True):
        q, args = "SELECT id,kind,content,source,trust,outcome,created FROM memory WHERE 1=1", []
        if kind:
            q += " AND kind=?"
            args.append(kind)
        if trusted_only:
            q += " AND trust IN ('user','verified')"  # unverified external info never becomes trusted context
        cols = ["id", "kind", "content", "source", "trust", "outcome", "created"]
        return [dict(zip(cols, r)) for r in self.db.execute(q + " ORDER BY id", args)]

    # ---- DNA
    def dna_set(self, key, value):
        self.db.execute("REPLACE INTO dna VALUES(?,?)", (key, json.dumps(value)))
        self.db.commit()

    def dna(self):
        return {k: json.loads(v) for k, v in self.db.execute("SELECT key,value FROM dna")}

    def dna_import(self, data: dict):
        for k, v in data.items():
            self.dna_set(k, v)

    def export(self):
        return {"schema": SCHEMA_VERSION, "dna": self.dna(), "memory": self.recall(trusted_only=False)}

    def reset(self, what: str = "all"):
        tables = {"all": ["cache", "memory", "dna"], "cache": ["cache"], "memory": ["memory"], "dna": ["dna"]}[what]
        for t in tables:
            self.db.execute(f"DELETE FROM {t}")
        self.db.commit()
