"""Does a plan-stage review for unspecified edge cases name the behaviors every builder missed?

Four builders built the project-model-selection plan and all failed the same four hidden-test groups. Each reviewer here
reads that plan (as it stood after both audits and the detail pass), the seed and the code, and lists behaviors the plan
leaves out. Prompt A is generic. Prompt B adds topic hints that were written AFTER the four misses were known, so its
hits are an upper bound. Scored by keyword rubric; the replies are kept for reading.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = Path(sys.argv[1])
OUT = HERE / "results" / "edge-review"
MODELS = os.environ.get("ER_MODELS", "claude-sonnet-4.6,claude-opus-4.6,ergo-1.0").split(",")
PLAN = "docs/implementation-plans/2-project-model-selection.md"
BASE = ("Read the plan at {plan} and the step detail files it points to under docs/implementation-plans/plan-details/"
        "project-model-selection/, the seed it came from, and the code they change. List the behaviors a careful reviewer "
        "would expect the plan to specify that it leaves out or leaves ambiguous. For each: the step, the behavior, and what "
        "the plan should say. Do not modify any file. Reply with a numbered list of at most 12 items.")
HINT = (" Pay particular attention to invalid, empty or null values in `.plan-tool/backends.json`; how backend and "
        "model names are normalized before they are compared; when a check runs (up front, or only when the setting is "
        "used); and what a setting causes to be skipped.")
PROMPTS = {"A-generic": BASE.format(plan=PLAN), "B-hinted": BASE.format(plan=PLAN) + HINT}
# the four hidden-test groups every builder failed, as keyword patterns over the reply
MISSES = {
    "null-default-backend": r"(null|none|empty).{0,120}default_backend|default_backend.{0,120}(null|none|empty|non-string)",
    "lazy-preflight": r"\blazy\b|lazily|preflight|pre-flight|eager",
    "backend-name-normalization": r"mixed.case|case.insensitiv|lowercase|casefold|whitespace|padded|\bstrip",
    "configured-model-skips-catalog": r"catalog|discovery",
}


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)


def main():
    os.environ.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="gc.auto", GIT_CONFIG_VALUE_0="0",
                      GIT_CONFIG_KEY_1="maintenance.auto", GIT_CONFIG_VALUE_1="false")
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="edge-review-")).resolve()
    work = tmp / "w"
    shutil.copytree(SRC, work, ignore=shutil.ignore_patterns("pytest-of-*"), symlinks=True)
    commit = sh("git", "-C", str(work), "log", "--format=%H", "--grep", "^gate 2 applied$").stdout.split()[0]
    for a in (["reset", "--hard", commit], ["clean", "-fdq"]):
        subprocess.run(["git", "-C", str(work), *a], check=True)
    records = []
    for model in MODELS:
        for name, prompt in PROMPTS.items():
            env = dict(os.environ, BENCH_TAG=f"flow/edge-{name}-{model}", BENCH_NO_BASH="1", BENCH_MAX_TURNS="60",
                       BENCH_MAX_INPUT="6000000")
            done = sh(str(HERE / "bedrock-agent"), "--model", model, "-p", prompt, cwd=work, env=env, timeout=1800)
            try:
                reply = json.loads(done.stdout.strip().splitlines()[-1])
            except (IndexError, ValueError):
                reply = {"is_error": True, "result": done.stderr[-300:]}
            text = reply.get("result", "")
            if reply.get("is_error") and any(s in text for s in ("SSO", "sso", "Token has expired", "budget cap")):
                sys.exit(f"{model}/{name}: stopped by login or cap: {text[:160]}")
            hits = {k: bool(re.search(p, text, re.I | re.S)) for k, p in MISSES.items()}
            rec = {"model": model, "prompt": name, "error": reply.get("is_error"), "cost": reply.get("total_cost_usd"),
                   "items": len(re.findall(r"^\s*\d+[.)]", text, re.M)), "hits": hits}
            (OUT / f"{model}-{name}.txt").write_text(text)
            records.append(rec)
            print(json.dumps(rec), flush=True)
            changed = sh("git", "-C", str(work), "status", "--porcelain").stdout.strip()
            if changed:  # a reviewer must not edit; undo and say so
                rec["modified_files"] = changed.splitlines()[:5]
                subprocess.run(["git", "-C", str(work), "reset", "--hard", "-q"], check=True)
                subprocess.run(["git", "-C", str(work), "clean", "-fdq"], check=True)
    (OUT / "summary.json").write_text(json.dumps(records, indent=1))
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
