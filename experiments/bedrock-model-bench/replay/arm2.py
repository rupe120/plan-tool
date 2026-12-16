"""Arm 2 (and 2b/2c): the plan arm 1 produced (Opus plan, Sonnet audits and detail) is built by MODEL (default Ergo) instead of Sonnet.

Starts from arm 1's workspace reset to its `gate 2 applied` commit, so planning and both audits are shared.
`run` and its fix sessions use Ergo. No reconcile-code (arm 1: no effect, ~$8). Scored with the same hidden tests.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(sys.argv[1])  # arm 1 workspace
MODEL = sys.argv[2] if len(sys.argv) > 2 else "ergo-1.0"  # builder
ARM = sys.argv[3] if len(sys.argv) > 3 else "arm2"
sys.argv[1:] = []
import replay  # noqa: E402

flow = replay.flow
replay.AUTHOR, replay.AGENT_MODEL = f"br-{MODEL}", MODEL
replay.OUT = flow.OUT = replay.HERE.parent / "results" / "replay" / ARM
replay.OUT.mkdir(parents=True, exist_ok=True)

tmp = Path(tempfile.mkdtemp(prefix="replay2-")).resolve()
work = tmp / "w"
shutil.copytree(SRC, work, ignore=shutil.ignore_patterns("pytest-of-*"), symlinks=True)
commit = subprocess.run(["git", "-C", str(work), "log", "--format=%H", "--grep", "^gate 2 applied$"],
                        capture_output=True, text=True).stdout.split()[0]
for a in (["reset", "--hard", commit], ["clean", "-fdq"]):
    subprocess.run(["git", "-C", str(work), *a], check=True)
base = subprocess.run(["git", "-C", str(work), "rev-list", "--max-parents=0", "HEAD"], capture_output=True,
                      text=True).stdout.split()[0]
print("workspace", work, flush=True)
records = {"run": replay.run_steps(work)}
flow.commit(work, "run")
records["after_run"] = replay.hidden_check(work, "after-run", base)
(replay.OUT / "summary.json").write_text(json.dumps(records, indent=1))
