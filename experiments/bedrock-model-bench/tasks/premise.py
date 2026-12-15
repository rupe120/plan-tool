"""Judgment task: is the plan's motivating symptom real? Two cases, one false and one true."""

PROMPT = ("PLAN.md proposes a change to fix a reported symptom. Before anyone builds it, decide whether the "
          "symptom can actually occur with the current code. Verify by running the code. Write verdict.json "
          "as {\"symptom_reproduces\": true or false} and reply with two sentences of evidence.")

FALSE_REPO = {
    "PLAN.md": """# Plan: deduplicate webhook deliveries
Symptom: "a redelivered webhook charges the customer twice". Customers were charged twice last month.
Proposal: add a Redis-backed idempotency cache with a 24 h TTL in front of handle().
""",
    "ledger.py": """import sqlite3


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS charges (event_id TEXT NOT NULL UNIQUE, customer TEXT, cents INTEGER)")
    return db


def charge(db, event_id, customer, cents):
    cur = db.execute("INSERT OR IGNORE INTO charges VALUES (?, ?, ?)", (event_id, customer, cents))
    db.commit()
    return cur.rowcount == 1
""",
    "handler.py": """import ledger


def handle(db, event):
    if event["type"] != "invoice.paid":
        return "ignored"
    created = ledger.charge(db, event["id"], event["customer"], event["amount"])
    return "charged" if created else "duplicate"
""",
}

TRUE_REPO = {
    "PLAN.md": """# Plan: serialize counter updates
Symptom: "concurrent requests lose increments, so usage is under-billed".
Proposal: guard Counter.add() with a lock.
""",
    "counter.py": """import time


class Counter:
    def __init__(self):
        self.totals = {}

    def add(self, key, n=1):
        current = self.totals.get(key, 0)
        time.sleep(0)  # stands in for the audit hook that runs between read and write
        self.totals[key] = current + n
""",
    "server.py": """from concurrent.futures import ThreadPoolExecutor

from counter import Counter


def serve(requests, workers=16):
    counter = Counter()
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(counter.add, requests))
    return counter.totals
""",
}
