"""SQLite storage for runs. One short-lived connection per call (thread safe)."""
import json
import sqlite3
import uuid
from datetime import datetime, timezone

SCHEMA = """CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY, case_id TEXT, created_at TEXT, model TEXT,
  sheet TEXT NOT NULL, state TEXT NOT NULL)"""
CALLS_SCHEMA = """CREATE TABLE IF NOT EXISTS calls (
  id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, ts TEXT, kind TEXT, participant TEXT, model TEXT,
  attempt INTEGER, outcome TEXT, content TEXT)"""


class Store:
    def __init__(self, path):
        self.path = str(path)
        with self._conn() as c:
            c.execute(SCHEMA)
            c.execute(CALLS_SCHEMA)

    def _conn(self):
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        return c

    def create(self, sheet, state, model=""):
        rid = uuid.uuid4().hex[:12]
        with self._conn() as c:
            c.execute("INSERT INTO runs VALUES (?,?,?,?,?,?)",
                      (rid, sheet.get("case_id", ""), datetime.now(timezone.utc).isoformat(),
                       model, json.dumps(sheet), json.dumps(state)))
        return rid

    def save_state(self, rid, state):
        with self._conn() as c:
            c.execute("UPDATE runs SET state=? WHERE id=?", (json.dumps(state), rid))

    def log_call(self, rid, rec):
        """Append-only record of what was received and returned. Kept even if the run is later deleted."""
        with self._conn() as c:
            c.execute("INSERT INTO calls (run_id, ts, kind, participant, model, attempt, outcome, content) "
                      "VALUES (?,?,?,?,?,?,?,?)",
                      (rid, datetime.now(timezone.utc).isoformat(), rec.get("kind", "call"),
                       rec.get("participant", ""), rec.get("model", ""), rec.get("attempt", 0),
                       rec.get("outcome", ""), rec.get("content", "")))

    def calls(self, limit=500):
        with self._conn() as c:
            rows = c.execute("SELECT * FROM calls ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in reversed(rows)]

    def get(self, rid):
        with self._conn() as c:
            r = c.execute("SELECT * FROM runs WHERE id=?", (rid,)).fetchone()
        return self._row(r) if r else None

    def delete(self, rid):
        """Returns True if a run was deleted. Permanent."""
        with self._conn() as c:
            return c.execute("DELETE FROM runs WHERE id=?", (rid,)).rowcount > 0

    def list(self):
        with self._conn() as c:
            rows = c.execute("SELECT * FROM runs ORDER BY created_at DESC LIMIT 50").fetchall()
        return [{"id": r["id"], "case_id": r["case_id"], "created_at": r["created_at"],
                 "status": json.loads(r["state"])["status"],
                 "version": json.loads(r["state"]).get("version", 1)} for r in rows]

    @staticmethod
    def _row(r):
        return {"id": r["id"], "case_id": r["case_id"], "created_at": r["created_at"],
                "model": r["model"], "sheet": json.loads(r["sheet"]), "state": json.loads(r["state"])}
