"""plan-tool with the Bedrock models registered as backends; its test gate runs sandboxed."""

import os
import shlex
import sys

import run_bench
import sandbox
from models import MODELS
from plan_tool import launcher
from plan_tool.cli import app


def gate(command: str, repo_root) -> tuple[int, str]:
    argv = shlex.split(command)
    if argv[:2] == ["uv", "run"]:
        argv = argv[2:]
    # the full suite does not finish inside the sandbox: gate on the files this bug touches
    argv = [t for a in argv for t in (os.environ["MB_GATE_TESTS"].split() if a == "tests/" else [a])]
    code, out = sandbox.run(f"PYTHONPATH={shlex.quote(str(repo_root))} {shlex.join(argv)}", str(repo_root), 600)
    return code, out[-2000:]


assert hasattr(launcher, "_run_test_gate")
launcher._run_test_gate = gate
for model in MODELS:
    run_bench.register(model)
sys.exit(app.main(sys.argv[1:]))
