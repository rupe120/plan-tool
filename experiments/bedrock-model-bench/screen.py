"""Stage 1: run every model on the discriminating tasks. Appends to results/screen.jsonl."""

import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import sandbox
from models import MODELS
from tasks import audit, bugfix, premise

HERE = Path(__file__).parent
OUT = HERE / "results" / "screen.jsonl"
CASES = {
    "bugfix": (bugfix.PROMPT, bugfix.REPO),
    "audit": (audit.PROMPT, audit.REPO),
    "premise-false": (premise.PROMPT, premise.FALSE_REPO),
    "premise-true": (premise.PROMPT, premise.TRUE_REPO),
}
lock = threading.Lock()


def score(case: str, work: Path) -> float:
    try:
        if case == "bugfix":
            (work / "hidden_test.py").write_text(bugfix.HIDDEN)
            _, out = sandbox.run("python -m pytest hidden_test.py -q -p no:cacheprovider", str(work))
            passed = int(m[-1]) if (m := re.findall(r"(\d+) passed", out)) else 0
            return passed / bugfix.HIDDEN.count("def test_")
        if case == "audit":
            found = {str(x).upper() for x in json.loads((work / "findings.json").read_text())}
            hit = len(found & audit.DEFECTS)
            return 2 * hit / (len(found) + len(audit.DEFECTS))
        verdict = json.loads((work / "verdict.json").read_text())["symptom_reproduces"]
        return float(verdict is (case == "premise-true"))
    except Exception:  # a missing or malformed artifact scores zero
        return 0.0


def one(job):
    model, case, trial = job
    prompt, repo = CASES[case]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        for name, text in repo.items():
            (work / name).write_text(text)
        env = dict(os.environ, BENCH_TAG=f"screen/{case}/{trial}")
        try:
            done = subprocess.run([str(HERE / "bedrock-agent"), "--model", model, "-p", prompt], cwd=work,
                                  env=env, capture_output=True, text=True, timeout=600)
            result = json.loads(done.stdout.strip().splitlines()[-1])
        except (subprocess.TimeoutExpired, IndexError, json.JSONDecodeError) as exc:
            result = {"is_error": True, "result": repr(exc)[:300], "usage": {}, "total_cost_usd": 0}
        row = {"model": model, "case": case, "trial": trial, "score": score(case, work),
               "cost": result.get("total_cost_usd", 0), "error": result["result"][:300] if result.get("is_error") else None,
               "reply": result.get("result", "")[:600], **result.get("usage", {})}
    with lock, OUT.open("a") as fh:
        fh.write(json.dumps(row) + "\n")
    print(f"{model:22} {case:14} {row['score']:.2f} ${row['cost']:.4f} {(row['error'] or '')[:100]}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--parallel", type=int, default=8)
    args = ap.parse_args()
    OUT.parent.mkdir(exist_ok=True)
    done = set()
    if OUT.exists():
        done = {(r["model"], r["case"], r["trial"]) for r in map(json.loads, OUT.read_text().splitlines()) if not r["error"]}
    jobs = [(m, c, t) for t in range(1, args.trials + 1) for c in CASES for m in args.models.split(",")
            if (m, c, t) not in done]
    with cf.ThreadPoolExecutor(args.parallel) as pool:
        list(pool.map(one, jobs))
