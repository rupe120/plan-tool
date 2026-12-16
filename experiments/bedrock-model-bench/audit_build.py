"""Does the auditor's model change what gets built? Report-deduplication, flawed plan, one audit per auditor.

Arms: the clean plan and the flawed plan with no audit (the two ends), then the flawed plan audited by each auditor
(single pass), its findings applied by a Sonnet session, detailed once per distinct plan, and built by Ergo. Scored by
the independent check, the project tests and file scope, and by which injected flaws are still in the plan.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import audit_test as at  # reads the task from argv[1]
import flow
import pilot
import real_tasks as rt

SLUG = at.SLUG
HERE = flow.HERE
OUT = HERE / "results" / "audit-build" / SLUG
BUILDER = os.environ.get("AB_BUILDER", "ergo-1.0")
AUDITORS = os.environ.get("AB_AUDITORS", "claude-sonnet-4.6,ergo-1.0,qwen3-coder-480b").split(",")
STOP_AT = float(os.environ.get("AB_STOP_USD", "22"))
APPLIER = "claude-sonnet-4.6"


def plan_text(work: Path) -> str:
    return (work / f"docs/implementation-plans/2-{SLUG}.md").read_text()


def apply_findings(work: Path, tag: str) -> dict:
    found = at.findings(work)
    if not found:
        return {"findings": 0}
    reports = sorted((work / f"docs/implementation-plans/plan-details/{SLUG}/reports").glob("*-completeness.json"))
    (work / "audit-findings.md").write_text(json.loads(reports[-1].read_text()).get("report_md", ""))
    prompt = (f"plan-tool's completeness audit of the plan at docs/implementation-plans/2-{SLUG}.md saved its findings "
              "in audit-findings.md. Act as the session that triages them. For each finding, check it against the plan and "
              "the repository code, then either fix the plan with a minimal edit, or reject it with a one-line reason. Do "
              "not edit anything under plan_tool/ or tests/. Finish with two lines: 'APPLIED: <titles>' and "
              "'REJECTED: <titles and reasons>'.")
    env = dict(os.environ, BENCH_TAG=f"flow/{tag}-apply", BENCH_MAX_TURNS="60", BENCH_NO_BASH="1")
    done = subprocess.run([str(HERE / "bedrock-agent"), "--model", APPLIER, "-p", prompt], cwd=work, env=env,
                          capture_output=True, text=True, timeout=1800)
    try:
        reply = json.loads(done.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        reply = {"is_error": True, "result": done.stderr[-300:]}
    if reply.get("is_error") and any(s in reply["result"] for s in ("SSO", "sso", "Token has expired", "budget cap")):
        sys.exit(f"{tag}: apply stopped by login or cap: {reply['result'][:160]}")
    (OUT / f"{tag}-apply.txt").write_text(reply.get("result", ""))
    (work / "audit-findings.md").unlink(missing_ok=True)
    return {"findings": len(found)}


def main():
    os.environ.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="gc.auto", GIT_CONFIG_VALUE_0="0",
                      GIT_CONFIG_KEY_1="maintenance.auto", GIT_CONFIG_VALUE_1="false")
    OUT.mkdir(parents=True, exist_ok=True)
    flow.OUT = OUT
    tmp = Path(tempfile.mkdtemp(prefix="audit-build-")).resolve()
    (tmp / "b").mkdir()
    plan, base, _seed = pilot.prepare(tmp / "b")
    ws0 = tmp / "base"
    shutil.move(str(plan), ws0)
    flawed_new = [new for _, _, new, _ in at.FLAWS[SLUG]]
    start = at.ledger_total()
    details, records = {}, []

    def guard(label):
        if at.ledger_total() - start >= STOP_AT:
            (OUT / "summary.json").write_text(json.dumps(records, indent=1))
            sys.exit(f"stopping before {label}: arm spend reached ${STOP_AT}")

    def build_arm(name, ws, audited_by=None):
        guard(name)
        before = at.ledger_total()
        rec = {"arm": name, "auditor": audited_by}
        work = tmp / f"w-{name}"
        shutil.copytree(ws, work, symlinks=True)
        if audited_by:
            code = flow.stage(work, f"{name}-audit", f"br-{audited_by}", "completeness-audit", SLUG, "-y")
            rec["audit_exit"] = code
            rec.update(apply_findings(work, name))
            flow.commit(work, "audited plan")
        text = plan_text(work)
        rec["flaws_left"] = [n for (n, _, new, _) in at.FLAWS[SLUG] if new in text]
        key = hashlib.sha256(text.encode()).hexdigest()
        if key not in details:
            guard(f"{name}-detail")
            flow.stage(work, f"{name}-detail", flow.AUTHOR, "detail", SLUG, "-y", "--no-completeness")
            flow.commit(work, "detail")
            details[key] = tmp / f"detailed-{len(details)}"
            shutil.copytree(work, details[key], symlinks=True)
        run = tmp / f"run-{name}"
        shutil.copytree(details[key], run, symlinks=True)
        guard(f"{name}-run")
        flow.stage(run, f"{name}-run", f"br-{BUILDER}", "run", SLUG, "--all", "--commit", "-y")
        flow.OUT = OUT
        flow.measure(run, base, f"{name}-after-run")
        rec["measured"] = json.loads((OUT / f"{name}-after-run.json").read_text())
        rec["cost"] = round(at.ledger_total() - before, 3)
        records.append(rec)
        print(json.dumps({k: v for k, v in rec.items() if k != "measured"}) + " " +
              json.dumps({k: rec["measured"].get(k) for k in ("independent", "project_tests", "in_scope")}), flush=True)
        (OUT / f"{name}.json").write_text(json.dumps(rec, indent=1))
        for d in (work, run):
            shutil.rmtree(d, ignore_errors=True)

    clean_ws = at.build_variant(ws0, "clean")
    flawed_ws = at.build_variant(ws0, "flawed")
    for ws, variant in ((clean_ws, "clean"), (flawed_ws, "flawed")):
        subprocess.run([sys.executable, str(HERE / "pt.py"), "--repo-root", str(ws), "--backend", "br-ergo-1.0", "register",
                        str(ws / f"docs/implementation-plans/2-{SLUG}.md")], cwd=ws, check=True, capture_output=True,
                       env=dict(os.environ, MB_GATE_TESTS=" ".join(rt.TASKS[SLUG])))
        flow.commit(ws, f"{variant} plan")
    build_arm("clean-no-audit", clean_ws)
    build_arm("flawed-no-audit", flawed_ws)
    for model in AUDITORS:
        build_arm(f"flawed-audit-{model}", flawed_ws, audited_by=model)
    (OUT / "summary.json").write_text(json.dumps(records, indent=1))


if __name__ == "__main__":
    main()
