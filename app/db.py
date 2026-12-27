"""PostgreSQL = facts that need constraints. MongoDB = flexible documents."""
import json, os
from datetime import datetime, timezone
import psycopg
from psycopg.rows import dict_row
from .config import ROOT, SLOTS, TOMORROW

_pg = _mongo = None

def pg():
    global _pg
    if _pg is None:
        _pg = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, row_factory=dict_row)
    return _pg

def mongo():
    global _mongo
    if _mongo is None:
        url = os.getenv("MONGO_URL", "mock")
        if url == "mock":
            import mongomock
            client = mongomock.MongoClient()
        else:
            from pymongo import MongoClient
            client = MongoClient(url, serverSelectionTimeoutMS=3000)
        _mongo = client["repair"]
    return _mongo

def log(collection, doc):
    mongo()[collection].insert_one({**doc, "at": datetime.now(timezone.utc)})

def reset():
    """Drop and reload mock data (demo only)."""
    data = json.loads((ROOT / "data/mock.json").read_text())
    for c in ("transcripts", "extractions", "decisions"):
        mongo()[c].delete_many({})
    with pg().transaction():
        pg().execute((ROOT / "sql/schema.sql").read_text())
        for i, name in enumerate(data["technicians"], 1):
            pg().execute("INSERT INTO technicians VALUES (%s,%s)", (i, name))
        rows = data["visits"] + data["waiting_list"]
        for i, (name, appliance, *slot) in enumerate(rows, 1):
            waiting = not slot
            pg().execute("INSERT INTO customers (id,name,phone) VALUES (%s,%s,%s)", (i, name, f"+91-00000-{i:05d}"))
            pg().execute("INSERT INTO visits VALUES (%s,%s,%s,%s,%s,%s)",
                         (i, i, appliance, TOMORROW, None if waiting else slot[0],
                          "waitlisted" if waiting else "booked"))
            if waiting:
                pg().execute("INSERT INTO waiting_list VALUES (%s,%s)", (i - len(data["visits"]), i))
            else:
                book(i, slot[0], "booked", "original booking")

def get_visit(visit_id):
    return pg().execute("""SELECT v.id, v.slot, v.status, v.appliance, v.customer_id, c.name, c.do_not_call
        FROM visits v JOIN customers c ON c.id=v.customer_id WHERE v.id=%s""", (visit_id,)).fetchone()

def book(visit_id, slot, status, reason):
    """Book or move a visit. Returns False (old booking untouched) if no technician is free."""
    for tech in pg().execute("SELECT id FROM technicians ORDER BY id").fetchall():
        try:
            with pg().transaction():
                pg().execute("""INSERT INTO schedule VALUES (%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (visit_id) DO UPDATE SET technician_id=EXCLUDED.technician_id,
                    slot=EXCLUDED.slot, status=EXCLUDED.status, reason=EXCLUDED.reason""",
                    (visit_id, tech["id"], TOMORROW, slot, status, reason))
                pg().execute("UPDATE visits SET slot=%s, status=%s WHERE id=%s", (slot, status, visit_id))
            return True
        except psycopg.errors.UniqueViolation:
            continue   # that technician is busy in this slot: try the next one
    return False

def mark(visit_id, status, reason):
    pg().execute("UPDATE schedule SET status=%s, reason=%s WHERE visit_id=%s", (status, reason, visit_id))
    pg().execute("UPDATE visits SET status=%s WHERE id=%s", (status, visit_id))

def release(visit_id, status):
    with pg().transaction():
        pg().execute("DELETE FROM schedule WHERE visit_id=%s", (visit_id,))
        pg().execute("UPDATE visits SET status=%s WHERE id=%s", (status, visit_id))

def open_slots():
    rows = pg().execute("SELECT slot, count(*) AS n FROM schedule GROUP BY slot").fetchall()
    used = {r["slot"]: r["n"] for r in rows}
    techs = pg().execute("SELECT count(*) AS n FROM technicians").fetchone()["n"]
    return [s for s in SLOTS if used.get(s, 0) < techs]

def schedule():
    return pg().execute((ROOT / "sql/schedule_by_technician.sql").read_text()).fetchall()
