"""The real plan-tool flow on one backlog bug: a shared plan, then one implementer per copy."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import real_tasks as rt

HERE = Path(__file__).resolve().parent
SLUG = sys.argv[1] if len(sys.argv) > 1 else "caller-attribution"
OUT = HERE / "results" / f"flow-{SLUG}"
SEED = HERE / ("flow-seed.md" if SLUG == "caller-attribution" else f"flow-seed-{SLUG}.md")
PLANNER, AUTHOR = "br-claude-opus-4.6", "br-claude-sonnet-4.6"
IMPLEMENTERS = ["kimi-k2.5", "qwen3-coder-480b"]


def stage(work: Path, label: str, backend: str, *args: str) -> int:
    env = dict(os.environ, PYTHONPATH=f"{HERE}:{rt.PLAN_TOOL}", BENCH_TAG=f"flow/{label}", BENCH_NO_BASH="1",
               BENCH_MAX_TURNS="120", BENCH_MAX_INPUT="6000000",
               MB_GATE_TESTS=" ".join(rt.TASKS[SLUG]))
    # anything that bypasses the chosen backend must fail, not use a subscription login
    shim = Path(tempfile.mkdtemp())
    (shim / "claude").write_text("#!/bin/sh\necho 'bare claude call blocked' >&2\nexit 97\n")
    (shim / "claude").chmod(0o755)
    env["PATH"] = f"{shim}:{env['PATH']}"
    log = OUT / f"{label}.log"
    ledger = HERE / "results" / "ledger.jsonl"
    seen = len(ledger.read_text().splitlines()) if ledger.exists() else 0
    with log.open("w") as fh:
        try:
            code = subprocess.run([sys.executable, str(HERE / "pt.py"), "--repo-root", str(work), "--backend", backend,
                                   *args], cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=fh,
                                  stderr=subprocess.STDOUT, timeout=3600).returncode
        except subprocess.TimeoutExpired:
            code = 124
    print(f"{label}: exit {code}", flush=True)
    # plan-tool does not print why a backend failed, so read it from the ledger
    errors = [json.loads(line).get("error") or "" for line in ledger.read_text().splitlines()[seen:]]
    if any(k in e for e in errors for k in ("budget cap", "SSO session", "from sso", "Token has expired", "ExpiredToken")):
        sys.exit(f"{label}: stopped by the spending cap or an expired login; later stages not run")
    return code


def measure(work: Path, base: str, label: str) -> None:
    changed = set(rt.git(work, "diff", "--name-only", base).split())
    changed |= set(rt.git(work, "ls-files", "--others", "--exclude-standard").split())
    code = sorted(f for f in changed if not f.startswith(("docs/", ".plan-tool/")))
    result = rt.validate(SLUG, work, Path(tempfile.mkdtemp()).resolve())
    allowed = json.loads((rt.CASES / f"{SLUG}.json").read_text())["allowed_files"]
    result.update(changed=code, in_scope=set(code) <= set(allowed))
    (OUT / f"{label}.json").write_text(json.dumps(result, indent=1))
    (OUT / f"{label}.diff").write_text(rt.git(work, "diff", base, "--", *code) if code else "")
    print(f"{label}: fixed={result['independent']} tests={result['project_tests']} in_scope={result['in_scope']}",
          flush=True)


def commit(work: Path, message: str) -> None:
    rt.git(work, "add", "-A")
    rt.git(work, "-c", "user.name=bench", "-c", "user.email=bench@example.invalid", "commit", "-qm", message,
           "--allow-empty")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="flow-")).resolve()
    print("workspace", tmp, flush=True)
    plan = rt.workspace(tmp)
    base = rt.git(plan, "rev-parse", "HEAD").strip()
    for key, value in (("user.name", "bench"), ("user.email", "bench@example.invalid")):
        rt.git(plan, "config", key, value)
    rt.git(plan, "switch", "-qc", "bench/flow")
    seeds = plan / "docs/implementation-plans/plan-seeds"
    seeds.mkdir(parents=True, exist_ok=True)
    shutil.copy(SEED, seeds / f"{SLUG}.md")
    # test runs leave their temp folders in the sandboxed workspace; keep them out of commits
    (plan / ".git/info/exclude").write_text("pytest-of-*/\n")
    commit(plan, "seed")
    if stage(plan, "1-create", PLANNER, "create", SLUG, "--from-existing", str(seeds / f"{SLUG}.md"),
             "--output-dir", "docs/implementation-plans", "--max-iterations", "3", "-y"):
        sys.exit("create failed; see results/flow/1-create.log")
    commit(plan, "plan")
    stage(plan, "2-audit", AUTHOR, "completeness-audit", SLUG, "--iterate", "--max-iterations", "3", "-y")
    commit(plan, "audited plan")
    stage(plan, "3-detail", AUTHOR, "detail", SLUG, "-y")
    commit(plan, "detail")
    for model in IMPLEMENTERS:
        work = tmp / f"run-{model}"
        shutil.copytree(plan, work, symlinks=True)
        stage(work, f"4-run-{model}", f"br-{model}", "run", SLUG, "--all", "--commit", "-y")
        measure(work, base, f"after-run-{model}")
        stage(work, f"5-reconcile-{model}", AUTHOR, "reconcile-code", SLUG, "--all", "-y")
        measure(work, base, f"after-reconcile-{model}")


if __name__ == "__main__":
    main()
