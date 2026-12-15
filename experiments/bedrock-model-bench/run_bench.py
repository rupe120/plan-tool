"""Stage 2: drive plan-tool's own bench matrix with Bedrock models registered as backends.

One process per model (plan-tool's active backend is process-global). Run with the bench venv and
PYTHONPATH set to the plan-tool checkout: the installed plan-tool interpreter has no pytest, which
makes bench score every implementation cell as 0 of 0 hidden tests.
"""

import argparse
import dataclasses
import os
from pathlib import Path

import sandbox
from plan_tool import backend, bench

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def hidden_tests(scratch: Path) -> tuple[int, int]:
    """bench._run_hidden_tests, but sandboxed, and failing loudly when nothing ran."""
    _, out = sandbox.run("python -m pytest hidden_tests.py -q --tb=no -p no:cacheprovider", str(scratch), 120)
    passed, total = bench._count_pytest_results(out)
    if not total:
        raise RuntimeError(f"hidden tests did not run: {out[-500:]}")
    return passed, total


def register(model: str) -> str:
    name = f"br-{model}"
    wrapper = str(HERE / "bedrock-agent")

    def argv(prompt: str) -> list[str]:
        return [wrapper, "--model", model, "-p", prompt]

    backend.register_backend(dataclasses.replace(
        backend.CLAUDE_BACKEND, name=name, binary=wrapper, batch_argv=argv, streaming_argv=argv, model_flag=None))
    return name


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--families", default=None)
    args = ap.parse_args()
    bench._run_hidden_tests = hidden_tests
    name = register(args.model)
    stamp = f"bedrock-{args.model}"
    corpus = REPO / "benchmarks" / "corpus"
    os.environ["BENCH_TAG"] = stamp
    bench.run_bench_matrix(REPO, corpus_root=corpus, stamp=stamp, backends=[name], trials=args.trials,
                           families=args.families.split(",") if args.families else None, timeout_s=600)
    bench.score_records(bench.bench_run_dir(REPO, stamp), corpus_root=corpus)
    print("done", stamp)
