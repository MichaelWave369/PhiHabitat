"""Bounded local artifact journal, no implicit eviction or operational state."""
import json
import sqlite3

from .core import canonical
from .habitat import verify


class Journal:
    def __init__(self,path): self.path=path

    def __enter__(self):
        self.db=sqlite3.connect(self.path,timeout=4)
        try:
            with self.db:
                version=self.db.execute("PRAGMA user_version").fetchone()[0]
                tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
                if (version,tables) not in ((0,set()),(1,{"runs"})):
                    raise ValueError("Incompatible local journal")
                self.db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, artifact BLOB NOT NULL)")
                self.db.execute("PRAGMA user_version=1")
        except BaseException:
            self.db.close()
            raise
        return self

    def __exit__(self,*_): self.db.close()

    def put(self,artifact):
        if not verify(artifact): raise ValueError("Invalid research receipt")
        body=canonical(artifact)
        if len(body)>768*1024: raise ValueError("Artifact over journal limit")
        key=artifact["receipt"]["receipt_sha256"]
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            found=self.db.execute("SELECT artifact FROM runs WHERE id=?",(key,)).fetchone()
            if found is not None:
                if found[0]!=body: raise ValueError("Conflicting stored receipt")
            else:
                if self.db.execute("SELECT count(*) FROM runs").fetchone()[0]>=128:
                    raise ValueError("Journal full; existing runs retained")
                self.db.execute("INSERT INTO runs VALUES(?,?)",(key,body))

    def history(self):
        rows=[]
        for key,body in self.db.execute("SELECT id,artifact FROM runs ORDER BY rowid DESC LIMIT 16"):
            if type(body) is not bytes or len(body)>768*1024: raise ValueError("Invalid stored bytes")
            artifact=json.loads(body)
            if not verify(artifact) or artifact["receipt"]["receipt_sha256"]!=key: raise ValueError("Stored receipt mismatch")
            rows.append({k:artifact[k] for k in ("configuration","guardian","receipt")})
        return rows
