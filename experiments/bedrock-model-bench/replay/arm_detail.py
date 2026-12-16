"""Detail written by a cheaper model: arm 1's plan at `gate 1 applied`, `detail` by MODEL, built by Ergo.

Compared with arm 2 (Sonnet detail with its completeness tail and a gate 2 audit, then Ergo builds), this arm runs
`detail --no-completeness` and no gate 2 audit, to keep the cost down, so detail model and those two steps both differ.
Scored with the same 10 hidden tests after `run`. No reconcile-code.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(sys.argv[1])
MODEL = sys.argv[2]
START = float(sys.argv[3])  # ledger total when the whole task began
STOP = float(sys.argv[4]) if len(sys.argv) > 4 else 20.0  # stop before `run` once the task has spent this much
sys.argv[1:] = []
import replay  # noqa: E402

flow = replay.flow
replay.AUTHOR, replay.AGENT_MODEL = "br-ergo-1.0", "ergo-1.0"
replay.OUT = flow.OUT = replay.HERE.parent / "results" / "replay" / f"arm-detail-{MODEL}"
replay.OUT.mkdir(parents=True, exist_ok=True)


def total() -> float:
    path = replay.HERE.parent / "results" / "ledger.jsonl"
    return sum(json.loads(l)["cost"] for l in path.read_text().splitlines())


tmp = Path(tempfile.mkdtemp(prefix="replay-detail-")).resolve()
work = tmp / "w"
shutil.copytree(SRC, work, ignore=shutil.ignore_patterns("pytest-of-*"), symlinks=True)
commit = subprocess.run(["git", "-C", str(work), "log", "--format=%H", "--grep", "^gate 1 applied$"],
                        capture_output=True, text=True).stdout.split()[0]
for a in (["reset", "--hard", commit], ["clean", "-fdq"]):
    subprocess.run(["git", "-C", str(work), *a], check=True)
base = subprocess.run(["git", "-C", str(work), "rev-list", "--max-parents=0", "HEAD"], capture_output=True,
                      text=True).stdout.split()[0]
print("workspace", work, flush=True)
before = total()
if flow.stage(work, "3-detail", f"br-{MODEL}", "detail", replay.SLUG, "-y", "--no-completeness"):
    sys.exit("detail failed; see 3-detail.log")
flow.commit(work, "detail")
detail_cost = round(total() - before, 2)
print(f"detail by {MODEL}: ${detail_cost}", flush=True)
if total() - START >= STOP:
    sys.exit(f"task spend reached ${STOP} before run; stopping")
records = {"detail_model": MODEL, "detail_cost": detail_cost, "run": replay.run_steps(work)}
flow.commit(work, "run")
records["after_run"] = replay.hidden_check(work, "after-run", base)
records["total_cost"] = round(total() - before, 2)
(replay.OUT / "summary.json").write_text(json.dumps(records, indent=1))
print(json.dumps(records), flush=True)
