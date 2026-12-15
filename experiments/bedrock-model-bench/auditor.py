"""Can a cheaper model run completeness-audit? Every auditor gets an identical copy of one plan.

Sonnet audits as the control. Each cheap model then builds from its own audited copy. Identical audited
plans share one detail pass, so only real differences cost more.
"""

import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import flow  # reads the task from argv[1]
import pilot
import real_tasks as rt

SLUG = flow.SLUG
BASE = flow.HERE / "results" / "auditor"
CONTROL = "claude-sonnet-4.6"
AUDITORS = [CONTROL, *pilot.IMPLEMENTERS]


def output(name: str) -> Path:
    flow.OUT = BASE / f"{SLUG}-{name}"
    flow.OUT.mkdir(parents=True, exist_ok=True)
    return flow.OUT


def plan_text(work: Path) -> str:
    return "".join(p.read_text() for p in sorted((work / "docs/implementation-plans").glob(f"*-{SLUG}.md")))


def audit_record(work: Path, before: str) -> dict:
    reports = sorted((work / f"docs/implementation-plans/plan-details/{SLUG}/reports").glob("*-completeness.json"))
    found = json.loads(reports[-1].read_text()).get("recommendations", []) if reports else []
    return {"report_saved": bool(reports), "findings": len(found),
            "high": sum(f.get("severity") in ("high", "critical") for f in found),
            "plan_changed": plan_text(work) != before}


def main():
    tmp = Path(tempfile.mkdtemp(prefix="auditor-")).resolve()
    (tmp / "p").mkdir()
    output("create")
    plan, base, seed = pilot.prepare(tmp / "p")
    pilot.create(plan, seed, "--max-iterations", "3")
    before = plan_text(plan)
    details = {}
    for model in AUDITORS:
        out = output(model)
        work = tmp / f"audit-{model}"
        shutil.copytree(plan, work, symlinks=True)
        code = flow.stage(work, "2-audit", f"br-{model}", "completeness-audit", SLUG, "--iterate",
                          "--max-iterations", "3", "-y")
        record = audit_record(work, before)
        record["exit"] = code
        (out / "audit.json").write_text(json.dumps(record, indent=1))
        print(f"audit by {model}: {record}", flush=True)
        flow.commit(work, "audited plan")
        if model == CONTROL:
            continue
        key = hashlib.sha256(plan_text(work).encode()).hexdigest()
        if key not in details:
            flow.stage(work, "3-detail", flow.AUTHOR, "detail", SLUG, "-y", "--no-completeness")
            flow.commit(work, "detail")
            details[key] = tmp / f"detailed-{len(details)}"
            shutil.copytree(work, details[key], symlinks=True)
        build = tmp / f"run-{model}"
        shutil.copytree(details[key], build, symlinks=True)
        flow.stage(build, "4-run", f"br-{model}", "run", SLUG, "--all", "--commit", "-y")
        flow.measure(build, base, "after-run")


if __name__ == "__main__":
    main()
