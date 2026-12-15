"""Stage 3: three real plan-tool backlog repairs on throwaway copies of a pinned revision.

Task definitions and independent checks come from the cases/ directory of https://bitbucket.org/protagona/model-benchmarking.
"""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import sandbox

HERE = Path(__file__).resolve().parent
PLAN_TOOL = HERE.parents[1]
CASES = Path(os.environ.get("BENCH_CASES", Path.home() / "bitbucket/protagona/model-benchmarking/cases"))
REVISION = "5ecee0880"
TASKS = {
    "caller-attribution": ["tests/test_shell.py", "tests/test_rate_limit_loop.py"],
    "self-reference": ["tests/test_roadmap_candidate.py"],
    "report-deduplication": ["tests/test_completeness_report.py"],
}


def git(work, *args):
    return subprocess.run(["git", "-C", str(work), *args], capture_output=True, text=True, check=True).stdout


def workspace(tmp: Path) -> Path:
    work = tmp / "work"
    work.mkdir()
    archive = subprocess.run(["git", "-C", str(PLAN_TOOL), "archive", REVISION], capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(work)], input=archive.stdout, check=True)
    git(work, "init", "-q")
    git(work, "add", "-A")
    git(work, "-c", "user.name=bench", "-c", "user.email=bench@example.invalid", "commit", "-qm", "base")
    return work


def validate(task: str, work: Path, tmp: Path) -> dict:
    """Independent check, project tests and scope. Runs in a copy that also holds the checker."""
    changed = [line[3:] for line in git(work, "status", "--porcelain", "-uall").splitlines()]
    allowed = json.loads((CASES / f"{task}.json").read_text())["allowed_files"]
    check_dir = tmp / "check"
    shutil.copytree(work, check_dir, ignore=shutil.ignore_patterns(".git", "pytest-of-*"))
    shutil.copy(CASES / "independent-checks.py", check_dir / "_independent_checks.py")
    frozen = subprocess.run(["git", "-C", str(PLAN_TOOL), "show", f"{REVISION}:tests/test_roadmap_candidate.py"],
                            capture_output=True, text=True, check=True).stdout
    (check_dir / "frozen-test-roadmap-candidate.py").write_text(frozen)
    root = str(check_dir.resolve())
    ind, ind_out = sandbox.run(f"PYTHONPATH={root} python _independent_checks.py {task} --workspace {root}", root, 120)
    tests, tests_out = sandbox.run(
        f"PYTHONPATH={root} python -m pytest {' '.join(TASKS[task])} -q -p no:cacheprovider", root, 400)
    return {"independent": ind == 0, "project_tests": tests == 0, "in_scope": not set(changed) - set(allowed),
            "changed": changed, "independent_output": ind_out[-600:], "tests_output": tests_out[-600:]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", help="model key, or 'baseline' to check the unfixed revision")
    ap.add_argument("--trials", type=int, default=1)
    args = ap.parse_args()
    for task in TASKS:
        for trial in range(1, args.trials + 1):
            spec = json.loads((CASES / f"{task}.json").read_text())
            out = HERE / "results" / "real" / f"{args.model}-{task}-{trial}"
            if (out / "result.json").exists():
                continue
            out.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory() as name:
                tmp = Path(name).resolve()
                work = workspace(tmp)
                reply = {}
                if args.model != "baseline":
                    env = dict(os.environ, BENCH_TAG=f"real/{task}/{trial}", BENCH_NO_BASH="1")
                    env.setdefault("BENCH_MAX_TURNS", "80")
                    env.setdefault("BENCH_MAX_INPUT", "3000000")
                    try:
                        done = subprocess.run([str(HERE / "bedrock-agent"), "--model", args.model, "-p", spec["prompt"]],
                                              cwd=work, env=env, capture_output=True, text=True, timeout=1800)
                        (out / "stream.jsonl").write_text(done.stdout + done.stderr)
                        reply = json.loads(done.stdout.strip().splitlines()[-1])
                    except (subprocess.TimeoutExpired, IndexError, json.JSONDecodeError) as exc:
                        reply = {"is_error": True, "result": repr(exc)[:300]}
                    git(work, "add", "-AN")
                    (out / "diff.patch").write_text(git(work, "diff"))
                result = validate(task, work, tmp)
                result.update(model=args.model, task=task, trial=trial, cost=reply.get("total_cost_usd", 0),
                              error=reply.get("result") if reply.get("is_error") else None)
                result["passed"] = all(result[k] for k in ("independent", "project_tests", "in_scope")) and not result["error"]
                (out / "result.json").write_text(json.dumps(result, indent=1))
            print(args.model, task, trial, "PASS" if result["passed"] else "fail",
                  {k: result[k] for k in ("independent", "project_tests", "in_scope")}, f"${result['cost']:.3f}", flush=True)


if __name__ == "__main__":
    main()
