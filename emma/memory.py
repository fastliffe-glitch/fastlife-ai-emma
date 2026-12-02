"""Mémoire contrôlée (SQLite) : lire, corriger, supprimer. Refuse les secrets évidents."""
import re
import sqlite3
from contextlib import closing

SECRET = re.compile(
    r"(mot de passe|password|passwd|api[_ -]?key|cl[ée] api|secret|token|seed phrase"
    r"|\b(nk|st|sk)_[A-Za-z0-9]{6,}|gh[pousr]_[A-Za-z0-9]{10,}|(?:\d[ -]?){13,19})", re.I)
CATEGORIES = {"preference", "projet", "regle_trading", "decision", "objectif", "methode"}


class Memory:
    def __init__(self, path):
        self.path = path
        self._run("CREATE TABLE IF NOT EXISTS memory"
                  "(category TEXT, key TEXT, value TEXT, PRIMARY KEY(category,key))")

    def _run(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as db, db:
            cur = db.execute(sql, args)
            return cur.fetchall(), cur.rowcount

    def set(self, category, key, value):
        if category not in CATEGORIES:
            raise ValueError("catégorie inconnue")
        if not (0 < len(key) <= 80 and 0 < len(value) <= 1000):
            raise ValueError("longueur invalide")
        if SECRET.search(f"{key} {value}"):
            raise ValueError("donnée sensible refusée")
        self._run("INSERT OR REPLACE INTO memory VALUES(?,?,?)", (category, key, value))

    def all(self):
        rows, _ = self._run("SELECT category,key,value FROM memory ORDER BY category,key")
        return [dict(zip(("category", "key", "value"), r)) for r in rows]

    def delete(self, category, key):
        return self._run("DELETE FROM memory WHERE category=? AND key=?", (category, key))[1] > 0
