"""Journal d'audit SQLite : date, méthode, chemin, statut. Jamais de contenu ni de jeton."""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

KEEP = 10_000


class Audit:
    def __init__(self, path):
        self.path = path
        self._run("CREATE TABLE IF NOT EXISTS audit"
                  "(id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, method TEXT, path TEXT, status INTEGER)")

    def _run(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute(sql, args).fetchall()

    def add(self, method, path, status):
        if path.startswith("/documents/"):
            path = "/documents/{name}"  # le nom de fichier peut être personnel
        self._run("INSERT INTO audit(at,method,path,status) VALUES(?,?,?,?)",
                  (datetime.now(timezone.utc).isoformat(), method[:10], path[:100], status))
        self._run("DELETE FROM audit WHERE id <= (SELECT MAX(id) FROM audit) - ?", (KEEP,))

    def last(self, limit=100):
        rows = self._run("SELECT at,method,path,status FROM audit ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(zip(("at", "method", "path", "status"), r)) for r in rows]
