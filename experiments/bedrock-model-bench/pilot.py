"""Audit-loop ablation on one bug, with every implementer on the same plan.

B: plan and detail with every built-in loop off. C: create's loop and completeness-audit.
D: C's audited plan plus detail's completeness pass. Scored after `run`.
"""

import shutil
import sys
import tempfile
from pathlib import Path

import flow  # reads the task from argv[1]
import real_tasks as rt

IMPLEMENTERS = ["kimi-k2.5", "ergo-1.0", "qwen3-coder-480b"]
SLUG = flow.SLUG
BASE = flow.HERE / "results" / "pilot"


def prepare(tmp: Path):
    plan = rt.workspace(tmp)
    base = rt.git(plan, "rev-parse", "HEAD").strip()
    for key, value in (("user.name", "bench"), ("user.email", "bench@example.invalid")):
        rt.git(plan, "config", key, value)
    rt.git(plan, "switch", "-qc", "bench/pilot")
    seeds = plan / "docs/implementation-plans/plan-seeds"
    seeds.mkdir(parents=True, exist_ok=True)
    shutil.copy(flow.SEED, seeds / f"{SLUG}.md")
    (plan / ".git/info/exclude").write_text("pytest-of-*/\n")
    flow.commit(plan, "seed")
    return plan, base, seeds / f"{SLUG}.md"


def output(setup: str):
    flow.OUT = BASE / f"{SLUG}-{setup}"
    flow.OUT.mkdir(parents=True, exist_ok=True)


def create(plan, seed, *extra):
    if flow.stage(plan, "1-create", flow.PLANNER, "create", SLUG, "--from-existing", str(seed),
                  "--output-dir", "docs/implementation-plans", "-y", *extra):
        sys.exit(f"create failed; see {flow.OUT}/1-create.log")
    flow.commit(plan, "plan")


def detail_and_run(setup, plan, base, tmp, *extra):
    """One detail pass, then every implementer works on its own copy of the same plan."""
    output(setup)
    flow.stage(plan, "3-detail", flow.AUTHOR, "detail", SLUG, "-y", *extra)
    flow.commit(plan, "detail")
    for model in IMPLEMENTERS:
        output(f"{setup}-{model}")
        work = tmp / f"run-{setup}-{model}"
        shutil.copytree(plan, work, symlinks=True)
        flow.stage(work, "4-run", f"br-{model}", "run", SLUG, "--all", "--commit", "-y")
        flow.measure(work, base, "after-run")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="pilot-")).resolve()

    output("B")
    (tmp / "b").mkdir()
    plan, base, seed = prepare(tmp / "b")
    create(plan, seed, "--no-iterate")
    detail_and_run("B", plan, base, tmp, "--no-completeness")

    output("C")
    (tmp / "c").mkdir()
    plan, base, seed = prepare(tmp / "c")
    create(plan, seed, "--max-iterations", "3")
    flow.stage(plan, "2-audit", flow.AUTHOR, "completeness-audit", SLUG, "--iterate", "--max-iterations", "3", "-y")
    flow.commit(plan, "audited plan")
    shared = tmp / "d"
    shutil.copytree(plan, shared, symlinks=True)
    detail_and_run("C", plan, base, tmp, "--no-completeness")
    detail_and_run("D", shared, base, tmp)


if __name__ == "__main__":
    main()
