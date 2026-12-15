"""Do failed real repairs reach a fix with follow-up rounds?

Each round offers only what a user would have: project test output, out-of-scope files and a
reviewer model's findings. The independent check measures the result and is never shown.
"""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

import real_tasks as rt

HERE = Path(__file__).resolve().parent
REVIEWER = "claude-sonnet-4.6"
ROUNDS = 2
STOPPED = ("budget cap", "SSO session")


class Stopped(Exception):
    pass


def agent(model, prompt, cwd, tag, **limits):
    env = dict(os.environ, BENCH_TAG=tag, BENCH_NO_BASH="1", **limits)
    try:
        done = subprocess.run([str(HERE / "bedrock-agent"), "--model", model, "-p", prompt], cwd=cwd, env=env,
                              capture_output=True, text=True, timeout=1800)
        reply = json.loads(done.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, IndexError, json.JSONDecodeError) as exc:
        reply = {"is_error": True, "result": repr(exc)[:300]}
    if reply.get("is_error") and any(s in reply["result"] for s in STOPPED):
        raise Stopped(reply["result"][:100])
    return reply


def diff(work):
    rt.git(work, "add", "-AN")
    return rt.git(work, "diff")


def check(task, work, tmp):
    return rt.validate(task, work, Path(tempfile.mkdtemp(dir=tmp)))


def review(model, task, spec, work, tmp, tag):
    """Review a throwaway copy, so the reviewer cannot change the candidate."""
    copy = Path(tempfile.mkdtemp(dir=tmp)) / "copy"
    subprocess.run(["cp", "-R", str(work), str(copy)], check=True)
    prompt = ("Review a candidate change against the task it was meant to complete. Read the surrounding code "
              "and trace every path that produces the reported behavior. Do not edit anything. List concrete "
              "problems, then end with exactly one line: VERDICT: APPROVE or VERDICT: REJECT.\n\n"
              f"## Task\n{spec['prompt']}\n\n## Candidate diff\n```diff\n{diff(work)[:60000] or '(no changes)'}\n```")
    reply = agent(model, prompt, copy, tag, BENCH_MAX_TURNS="40", BENCH_MAX_INPUT="1500000")
    text = reply.get("result", "")
    approved = not reply.get("is_error") and text.rstrip().rstrip("*`").endswith("VERDICT: APPROVE")
    return approved, text, reply.get("total_cost_usd", 0)


def run(name):
    out = HERE / "results" / "repair" / name
    if (out / "result.json").exists():
        return
    first = json.loads((HERE / "results" / "real" / name / "result.json").read_text())
    model, task, trial = first["model"], first["task"], first["trial"]
    spec = json.loads((rt.CASES / f"{task}.json").read_text())
    out.mkdir(parents=True, exist_ok=True)
    history, spent = [], 0.0
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d).resolve()
        work = rt.workspace(tmp)
        patch = (HERE / "results" / "real" / name / "diff.patch").read_text()
        if patch.strip():
            subprocess.run(["git", "-C", str(work), "apply", "--whitespace=nowarn"], input=patch, text=True, check=True)
        for number in range(ROUNDS + 1):
            truth = check(task, work, tmp)
            approved, findings, cost = review(REVIEWER, task, spec, work, tmp, f"repair/{name}/review{number}")
            spent += cost
            done = approved and truth["project_tests"] and truth["in_scope"]
            history.append({"round": number, "fixed": truth["independent"], "tests": truth["project_tests"],
                            "in_scope": truth["in_scope"], "approved": approved, "loop_says_done": done,
                            "review": findings[-1500:]})
            if done or number == ROUNDS:
                break
            extra = [f for f in truth["changed"] if f not in spec["allowed_files"]]
            feedback = [f"## Review findings\n{findings[-4000:]}"]
            if not truth["project_tests"]:
                feedback.append(f"## Project tests fail\n{truth['tests_output']}")
            if extra:
                feedback.append(f"## Files outside the allowed list; revert or remove your changes to them\n{extra}")
            prompt = (f"{spec['prompt']}\n\nYour earlier changes are already in the working tree. Address this "
                      "feedback, checking each point against the code before acting on it.\n\n" + "\n\n".join(feedback))
            reply = agent(model, prompt, work, f"repair/{name}/fix{number + 1}",
                          BENCH_MAX_TURNS="120", BENCH_MAX_INPUT="6000000")
            spent += reply.get("total_cost_usd", 0)
        (out / "diff.patch").write_text(diff(work))
    last = history[-1]
    result = {"model": model, "task": task, "trial": trial, "first_cost": first["cost"], "loop_cost": spent,
              "fixed_before": first["independent"], "fixed": last["fixed"],
              "clean": last["fixed"] and last["tests"] and last["in_scope"], "loop_says_done": last["loop_says_done"],
              "rounds": last["round"], "history": history}
    (out / "result.json").write_text(json.dumps(result, indent=1))
    print(name, "fixed" if result["fixed"] else "NOT fixed", "clean" if result["clean"] else "unclean",
          "loop-done" if result["loop_says_done"] else "loop-open", f"rounds={result['rounds']} ${spent:.2f}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", help="directory name under results/real")
    try:
        run(ap.parse_args().name)
    except Stopped as exc:
        print("stopped:", exc, flush=True)
