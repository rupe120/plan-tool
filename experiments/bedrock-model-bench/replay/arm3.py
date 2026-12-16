"""Arm 3: Sonnet plans from the seed; Sonnet audits, applies and writes detail; Ergo builds.

Same seed (with the same additions), stages and hidden tests as arm 1. `run` and its fix sessions use Ergo.
reconcile-code is skipped (arm 1: no effect, about $8); the after-reconcile check then repeats after-run.
"""
import sys

import replay  # noqa: E402

flow = replay.flow
replay.PLANNER = "br-claude-sonnet-4.6"
replay.OUT = flow.OUT = replay.HERE.parent / "results" / "replay" / "arm3"
_stage, _run_steps = flow.stage, replay.run_steps


def stage(work, label, backend, *args):
    if label == "6-reconcile":
        print("6-reconcile: skipped", flush=True)
        return 0
    return _stage(work, label, backend, *args)


def run_steps(work, *a, **k):
    saved = replay.AUTHOR, replay.AGENT_MODEL
    replay.AUTHOR, replay.AGENT_MODEL = "br-ergo-1.0", "ergo-1.0"
    try:
        return _run_steps(work, *a, **k)
    finally:
        replay.AUTHOR, replay.AGENT_MODEL = saved


flow.stage, replay.run_steps = stage, run_steps
replay.main()
