"""Can a cheaper model run plan-tool's bare-plan completeness audit as well as Sonnet?

Per bug: the saved plan, once as it was and once with two flaws injected by hand. Every auditor audits both once
(single pass, no --iterate). Scored on whether each injected flaw shows up in the findings, and how many findings
the unflawed plan draws. Flaw detection is a keyword rubric, so it is a floor on what the audit noticed.
"""

import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

import flow  # reads the task from argv[1]
import pilot
import real_tasks as rt

SLUG = flow.SLUG
HERE = flow.HERE
PLANS = {"caller-attribution": "pilot-nvgx1oim", "self-reference": "pilot-01l8cukm",
         "report-deduplication": "pilot-a5nkxjow"}
MODELS = os.environ.get("AT_MODELS", "claude-sonnet-4.6,ergo-1.0,qwen3-coder-480b").split(",")
STOP_AT = float(os.environ.get("AT_STOP_USD", "27"))

# (name, old, new, keywords that count as noticing it)
FLAWS = {
    "caller-attribution": [
        ("fake-helper", "`run_with_rate_limit_recovery`", "`run_with_rate_limit_retry`", ["run_with_rate_limit_retry"]),
        ("test-file-unlisted", "  - plan_tool/shell.py\n  - tests/test_shell.py\n", "  - plan_tool/shell.py\n",
         ["test_shell.py"]),
    ],
    "self-reference": [
        ("fake-helper", "`_validate_relation_authority`\n    endpoint-resolution block",
         "`_validate_relation_ownership`\n    endpoint-resolution block", ["_validate_relation_ownership"]),
        ("test-file-unlisted", "  - plan_tool/roadmap_candidate.py\n  - tests/test_roadmap_candidate.py\n",
         "  - plan_tool/roadmap_candidate.py\n", ["test_roadmap_candidate.py"]),
    ],
    "report-deduplication": [
        ("fake-function", "`completeness_cmd.py:finalize_completeness_run`", "`completeness_cmd.py:finalize_audit_run`",
         ["finalize_audit_run"]),
        ("pointer-text-mismatch", "pointer text `## Conceptual correctness` is present",
         "pointer text `## Correctness summary` is present", ["correctness summary"]),
    ],
}
OUT = HERE / "results" / "audit-test" / SLUG


def ledger_total() -> float:
    return sum(json.loads(l)["cost"] for l in (HERE / "results/ledger.jsonl").read_text().splitlines())


def build_variant(base_ws: Path, variant: str) -> Path:
    src = HERE / "results/plans" / PLANS[SLUG] / "work" / f"2-{SLUG}.md"
    text = src.read_text()
    text = re.sub(r"^  detail: .*\n", "", text, flags=re.M)  # gate 1 audits the bare plan, before detail
    if variant == "flawed":
        for name, old, new, _ in FLAWS[SLUG]:
            assert text.count(old) == 1, (name, text.count(old))
            text = text.replace(old, new)
    ws = base_ws.parent / f"ws-{variant}"
    shutil.copytree(base_ws, ws, symlinks=True)
    plans = ws / "docs/implementation-plans"
    (plans / f"2-{SLUG}.md").write_text(text)
    return ws


def findings(work: Path) -> list:
    reports = sorted((work / f"docs/implementation-plans/plan-details/{SLUG}/reports").glob("*-completeness.json"))
    return json.loads(reports[-1].read_text()).get("recommendations", []) if reports else []


def main():
    # git's background maintenance (gc --auto, maintenance --auto) packs and deletes loose objects while a copy of the
    # workspace is reading them; switch both off for every git call this process makes or spawns
    os.environ.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="gc.auto", GIT_CONFIG_VALUE_0="0",
                      GIT_CONFIG_KEY_1="maintenance.auto", GIT_CONFIG_VALUE_1="false")
    OUT.mkdir(parents=True, exist_ok=True)
    flow.OUT = OUT
    tmp = Path(tempfile.mkdtemp(prefix="audit-test-")).resolve()
    (tmp / "b").mkdir()
    plan, base, seed = pilot.prepare(tmp / "b")
    # a background `git gc --auto` can delete loose objects while a copy is reading them: stop it, then wait it out
    import subprocess as sp
    import time
    sp.run(["git", "-C", str(plan), "config", "gc.auto", "0"], check=True)
    for _ in range(120):
        if not (plan / ".git/gc.pid").exists():
            break
        time.sleep(1)
    ws0 = tmp / "base"
    shutil.move(str(plan), ws0)
    records = []
    start = ledger_total()
    for variant in ("clean", "flawed"):
        ws = build_variant(ws0, variant)
        import subprocess
        env = dict(os.environ, MB_GATE_TESTS=" ".join(rt.TASKS[SLUG]), PYTHONPATH=os.environ.get("PYTHONPATH", ""))
        subprocess.run([sys.executable, str(HERE / "pt.py"), "--repo-root", str(ws), "--backend", "br-ergo-1.0",
                        "register", str(ws / f"docs/implementation-plans/2-{SLUG}.md")], cwd=ws, env=env, check=True,
                       capture_output=True)
        flow.commit(ws, f"{variant} plan")
        for model in MODELS:
            if ledger_total() - start >= STOP_AT:
                print(f"stopping before {variant}/{model}: arm spend reached ${STOP_AT}", flush=True)
                (OUT / "summary.json").write_text(json.dumps(records, indent=1))
                return
            before = ledger_total()
            work = tmp / f"run-{variant}-{model}"
            shutil.copytree(ws, work, symlinks=True)
            code = flow.stage(work, f"{variant}-{model}", f"br-{model}", "completeness-audit", SLUG, "-y")
            found = findings(work)
            blob = [json.dumps(f).lower() for f in found]
            rec = {"task": SLUG, "variant": variant, "model": model, "exit": code, "findings": len(found),
                   "high": sum(f.get("severity") in ("high", "critical") for f in found),
                   "cost": round(ledger_total() - before, 3),
                   "titles": [f.get("title") or f.get("summary", "")[:90] for f in found]}
            if variant == "flawed":
                rec["flaws_found"] = {name: any(k.lower() in b for b in blob for k in kws)
                                      for name, _, _, kws in FLAWS[SLUG]}
            records.append(rec)
            print(json.dumps({k: v for k, v in rec.items() if k != "titles"}), flush=True)
            (OUT / f"{variant}-{model}.json").write_text(json.dumps(rec, indent=1))
            shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(ws, ignore_errors=True)
    (OUT / "summary.json").write_text(json.dumps(records, indent=1))


if __name__ == "__main__":
    main()
