"""Finish setup D of report-deduplication from the plan and workspaces the crashed run left."""

import shutil
import sys
from pathlib import Path

sys.argv = [sys.argv[0], "report-deduplication", sys.argv[1]]
import pilot  # noqa: E402

flow, rt, tmp = pilot.flow, pilot.rt, Path(sys.argv[2])
plan = tmp / "d"
base = rt.git(plan, "rev-list", "--max-parents=0", "HEAD").strip()
for model in pilot.IMPLEMENTERS:
    pilot.output(f"D-{model}")
    work = tmp / f"run-D-{model}"
    if not work.exists():
        shutil.copytree(plan, work, symlinks=True)
        flow.stage(work, "4-run", f"br-{model}", "run", pilot.SLUG, "--all", "--commit", "-y")
    flow.measure(work, base, "after-run")
