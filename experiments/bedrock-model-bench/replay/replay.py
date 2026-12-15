"""Seed to implementation for project-model-selection, scored against tests the real feature shipped.

Arm 1: Opus plans; Sonnet audits, applies findings, writes detail, implements and reconciles.
After each audit a Sonnet session applies or rejects the findings, as a person would. Each failed
`run` gets up to MAX_RERUNS re-runs, which are counted. Not included: /code-review.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
SLUG = "project-model-selection"
_args = sys.argv[1:]
sys.argv[1:] = [SLUG, *_args]
import real_tasks as rt  # noqa: E402

GATE_TESTS = ["tests/cli/test_app.py", "tests/test_backend.py", "tests/test_backend_config.py",
              "tests/test_launcher.py", "tests/test_shell.py", "tests/cli/test_package_surface.py"]
rt.TASKS[SLUG] = GATE_TESTS
import flow  # noqa: E402
import sandbox  # noqa: E402
from check_tests import AFTER, SEED_REV, SEED, export, git  # noqa: E402

PLANNER, AUTHOR = "br-claude-opus-4.6", "br-claude-sonnet-4.6"  # plan-tool backend names
AGENT_MODEL = "claude-sonnet-4.6"
MAX_RERUNS = 4
OUT = HERE.parent / "results" / "replay" / "arm1"
flow.OUT = OUT
HIDDEN = [i for i in json.loads((HERE / "hidden-tests.json").read_text())["behavior"]
          if i.startswith("tests/cli/test_app.py")]
NOT_A_RESULT = ("budget cap", "SSO session", "from sso", "Token has expired", "ExpiredToken", "AccessDenied")


def ledger_cost(prefix: str) -> float:
    path = flow.HERE / "results" / "ledger.jsonl"
    return sum(json.loads(l)["cost"] for l in path.read_text().splitlines() if json.loads(l)["tag"].startswith(prefix))


def agent(label: str, prompt: str, cwd: Path, bash: bool = False) -> str:
    import os
    env = dict(os.environ, BENCH_TAG=f"flow/{label}", BENCH_MAX_TURNS="80", BENCH_MAX_INPUT="6000000")
    if not bash:
        env["BENCH_NO_BASH"] = "1"
    done = subprocess.run([str(flow.HERE / "bedrock-agent"), "--model", AGENT_MODEL, "-p", prompt], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=1800)
    try:
        reply = json.loads(done.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        reply = {"is_error": True, "result": done.stderr[-300:]}
    if reply.get("is_error") and any(s in reply["result"] for s in NOT_A_RESULT):
        sys.exit(f"{label}: not a model result: {reply['result'][:200]}")
    (OUT / f"{label}.txt").write_text(reply.get("result", ""))
    return reply.get("result", "")


def latest_report(work: Path):
    reports = sorted((work / f"docs/implementation-plans/plan-details/{SLUG}/reports").glob("*-completeness.json"))
    return json.loads(reports[-1].read_text()) if reports else None


def apply_findings(work: Path, gate: str) -> dict:
    """The session step: act on the audit's findings, or say why not."""
    report = latest_report(work)
    found = (report or {}).get("recommendations") or []
    record = {"gate": gate, "findings": len(found), "high": sum(f.get("severity") in ("high", "critical") for f in found)}
    if not found:
        return record
    (work / "audit-findings.md").write_text(report.get("report_md", ""))
    before = subprocess.run(["git", "-C", str(work), "diff", "--stat"], capture_output=True, text=True).stdout
    detail = f"{work}/docs/implementation-plans/plan-details/{SLUG}/" if gate == "gate2" else None
    reply = agent(f"apply-{gate}", (
        f"plan-tool's completeness audit of the plan at docs/implementation-plans/*-{SLUG}.md saved its findings in "
        "audit-findings.md. Act as the session that triages them. For each finding, check it against the plan "
        "and the repository code, then either fix the plan"
        + (" or its step detail files under docs/implementation-plans/plan-details/" + SLUG + "/" if detail else "")
        + " with a minimal edit, or reject it with a one-line reason. Do not edit anything under plan_tool/ or "
        "tests/, and do not add detail the plan stage should not carry. Finish with two lines: "
        "'APPLIED: <finding titles>' and 'REJECTED: <finding titles and reasons>'."), work)
    changed = subprocess.run(["git", "-C", str(work), "diff", "--stat"], capture_output=True, text=True).stdout
    record.update(plan_changed=changed != before, summary=reply[-600:])
    (work / "audit-findings.md").unlink(missing_ok=True)
    return record


def run_steps(work: Path, fixes: int = 0, after_accept: bool = False) -> dict:
    """`run --all`; when a step stops, a session fixes it and plan-tool accepts it, as the directives describe."""
    if after_accept:  # accepting a step leaves the plan file changed, and run --commit needs a clean tree
        flow.commit(work, "accepted step")
        label = f"5-continue{fixes}"
        code = flow.stage(work, label, AUTHOR, "run", SLUG, "--all", "--commit", "-y")
    else:
        label = "5-run"
        code = flow.stage(work, label, AUTHOR, "run", SLUG, "--all", "--commit", "-y")
    while code and fixes < MAX_RERUNS:
        fixes += 1
        log = (OUT / f"{label}.log").read_text(errors="replace")
        step = (re.findall(r"step (\d+) (?:exited with code|not accepted)", log) or ["1"])[-1]
        agent(f"fix-step{step}-try{fixes}", (
            f"plan-tool's `run` stopped on step {step} of the plan in docs/implementation-plans/*-{SLUG}.md. Its output "
            f"ends:\n\n{log[-3500:]}\n\nFix the code and tests so this step passes: read the step's detail file, run the "
            "failing tests, and change only what the step needs. Do not edit the plan or its detail files. Finish with one "
            "line saying what you changed."), work, bash=True)
        flow.commit(work, f"hand fix, step {step}")
        label = f"5-accept{fixes}"
        code = flow.stage(work, label, AUTHOR, "run", SLUG, "--step", step, "--accept", "-y")
        if not code:
            flow.commit(work, f"accepted step {step}")
            label = f"5-continue{fixes}"
            code = flow.stage(work, label, AUTHOR, "run", SLUG, "--all", "--commit", "-y")
    return {"fix_attempts": fixes, "finished": code == 0}


def hidden_count(tree: Path) -> int:
    """Hidden tests passing in a copy of `tree`, with the shipped test file laid over its own."""
    check = Path(tempfile.mkdtemp(prefix="replay-check-")).resolve()
    shutil.copytree(tree, check / "w", ignore=shutil.ignore_patterns(".git", "pytest-of-*"))
    w = check / "w"
    (w / "tests/cli/test_app.py").write_text(git("show", f"{AFTER}:tests/cli/test_app.py"))
    ids = " ".join(f"'{i}'" for i in HIDDEN)
    sandbox.run(f"PYTHONPATH={w} python -m pytest {ids} -p no:cacheprovider -q -rA > _hidden.txt 2>&1", str(w), 600)
    report = (w / "_hidden.txt").read_text(errors="replace")
    base = lambda line: re.sub(r"\[.*", "", line)
    passed = {base(m) for m in re.findall(r"^PASSED (\S+)", report, re.M)}
    failed = {base(m) for m in re.findall(r"^(?:FAILED|ERROR) (\S+)", report, re.M)}
    return len({i for i in HIDDEN if i in passed and i not in failed})


def hidden_check(work: Path, name: str, base: str) -> dict:
    passed = hidden_count(work)
    gate = sandbox.run(f"PYTHONPATH={work} python -m pytest {' '.join(GATE_TESTS)} -p no:cacheprovider -q -n auto",
                       str(work), 600)
    changed = subprocess.run(["git", "-C", str(work), "diff", "--name-only", base], capture_output=True, text=True)
    result = {"stage": name, "hidden_passed": passed, "hidden_total": len(HIDDEN), "own_tests_pass": gate[0] == 0,
              "changed_code": sorted(f for f in changed.stdout.split() if f.startswith(("plan_tool/", "tests/")))}
    (OUT / f"{name}.json").write_text(json.dumps(result, indent=1))
    print(f"{name}: hidden {passed}/{len(HIDDEN)}, own tests pass={gate[0] == 0}, files={len(result['changed_code'])}",
          flush=True)
    return result


def resume_workspace(saved: str):
    """Reset a saved workspace to just before `run`, keeping the planning stages' results."""
    work = Path(saved)
    commit = subprocess.run(["git", "-C", str(work), "log", "--format=%H", "--grep", "^gate 2 applied$"],
                            capture_output=True, text=True).stdout.split()[0]
    for args in (["reset", "--hard", commit], ["clean", "-fdq"]):
        subprocess.run(["git", "-C", str(work), *args], check=True)
    old = OUT / "first-attempt-run-stages"
    old.mkdir(exist_ok=True)
    for f in [*OUT.glob("5-*"), *OUT.glob("6-*"), *OUT.glob("after-*.json"), *OUT.glob("fix-*")]:
        shutil.move(str(f), old / f.name)
    base = subprocess.run(["git", "-C", str(work), "rev-list", "--max-parents=0", "HEAD"], capture_output=True,
                          text=True).stdout.split()[0]
    kept = json.loads((OUT / "summary.json").read_text())
    return work, base, {k: kept[k] for k in ("gate1", "gate2")}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "--continue":
        # carry on in the saved workspace: step 1 was fixed and accepted, so continue from step 2
        work = Path(sys.argv[3])
        base = subprocess.run(["git", "-C", str(work), "rev-list", "--max-parents=0", "HEAD"], capture_output=True,
                              text=True).stdout.split()[0]
        records = json.loads((OUT / "summary.json").read_text())
        records = {k: records[k] for k in ("gate1", "gate2")}
        records["run"] = run_steps(work, fixes=1, after_accept=True)
        flow.commit(work, "run")
        records["after_run"] = hidden_check(work, "after-run", base)
        flow.stage(work, "6-reconcile", AUTHOR, "reconcile-code", SLUG, "--all", "-y")
        flow.commit(work, "reconcile")
        records["after_reconcile"] = hidden_check(work, "after-reconcile", base)
        (OUT / "summary.json").write_text(json.dumps(records, indent=1))
        return
    if len(sys.argv) > 2 and sys.argv[2] == "--resume":
        work, base, records = resume_workspace(sys.argv[3])
        records["run"] = run_steps(work)
        flow.commit(work, "run")
        records["after_run"] = hidden_check(work, "after-run", base)
        flow.stage(work, "6-reconcile", AUTHOR, "reconcile-code", SLUG, "--all", "-y")
        flow.commit(work, "reconcile")
        records["after_reconcile"] = hidden_check(work, "after-reconcile", base)
        (OUT / "summary.json").write_text(json.dumps(records, indent=1))
        return
    tmp = Path(tempfile.mkdtemp(prefix="replay-")).resolve()
    work = export(SEED_REV)
    shutil.move(str(work), tmp / "w")
    work = tmp / "w"
    for args in (["init", "-q"], ["config", "user.name", "bench"], ["config", "user.email", "bench@example.invalid"],
                 ["switch", "-qc", "bench/replay"]):
        subprocess.run(["git", "-C", str(work), *args], check=True)
    (work / ".git/info/exclude").write_text("pytest-of-*/\naudit-findings.md\n")
    # today's create refuses the 2026-11 seed for two missing sections; add them from the seed's own scope text
    with (work / SEED).open("a") as fh:
        fh.write((HERE / "seed-additions.md").read_text())
    flow.commit(work, "seed")
    base = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    steps, records = [], {}
    seed = work / SEED
    if flow.stage(work, "1-create", PLANNER, "create", SLUG, "--from-existing", str(seed),
                  "--output-dir", "docs/implementation-plans", "-y", "--max-iterations", "3"):
        sys.exit("create failed; see 1-create.log")
    flow.commit(work, "plan")
    flow.stage(work, "2-gate1-audit", AUTHOR, "completeness-audit", SLUG, "--iterate", "--max-iterations", "3", "-y")
    records["gate1"] = apply_findings(work, "gate1")
    flow.commit(work, "gate 1 applied")
    flow.stage(work, "3-detail", AUTHOR, "detail", SLUG, "-y")
    flow.commit(work, "detail")
    flow.stage(work, "4-gate2-audit", AUTHOR, "completeness-audit", SLUG, "--iterate", "--max-iterations", "3", "-y")
    records["gate2"] = apply_findings(work, "gate2")
    flow.commit(work, "gate 2 applied")
    records["run"] = run_steps(work)
    flow.commit(work, "run")
    records["after_run"] = hidden_check(work, "after-run", base)
    flow.stage(work, "6-reconcile", AUTHOR, "reconcile-code", SLUG, "--all", "-y")
    flow.commit(work, "reconcile")
    records["after_reconcile"] = hidden_check(work, "after-reconcile", base)
    (OUT / "summary.json").write_text(json.dumps(records, indent=1))


if __name__ == "__main__":
    main()
