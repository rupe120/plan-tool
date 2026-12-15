"""Summarize stage 2 (plan-tool bench) records per model and family."""

import collections
import json
import statistics
from pathlib import Path

RUNS = Path(__file__).resolve().parents[2] / ".plan-tool" / "bench" / "runs"
FAMILIES = ("proposal", "detail", "reconcile", "implementation", "apply")

print("model".ljust(20), *[f[:9].rjust(9) for f in FAMILIES], "  hidden  recall  $/matrix  median_s  trials  failures")
for run in sorted(RUNS.glob("bedrock-*")):
    rows = [json.loads(line) for line in (run / "records.jsonl").read_text().splitlines()]
    by = collections.defaultdict(list)
    for r in rows:
        by[r["family"]].append(r)
    trials = max(r["trial"] for r in rows)
    cells = [f"{statistics.mean((r.get('score') or {}).get('value', 0) for r in by[f]):9.2f}" if by[f] else "        -" for f in FAMILIES]
    passed = sum(r["artifact"].get("hidden_tests_passed", 0) for r in by["implementation"] if r.get("artifact"))
    total = sum(r["artifact"].get("hidden_tests_total", 0) for r in by["implementation"] if r.get("artifact"))
    recall = [r["score"]["recall"] for r in by["reconcile"] if r.get("score")]
    cost = sum(r.get("cost_usd") or 0 for r in rows) / trials
    failures = collections.Counter(r["failure_kind"] for r in rows if r["failure_kind"])
    print(run.name[8:].ljust(20), *cells, f"  {passed}/{total}".ljust(9), f"{statistics.mean(recall) if recall else 0:6.2f}",
          f"  {cost:7.2f}", f"  {statistics.median(r['wall_clock_ms'] for r in rows) / 1000:8.0f}", f"  {trials}", f"  {dict(failures) or ''}")
