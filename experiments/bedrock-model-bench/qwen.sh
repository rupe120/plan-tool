#!/bin/sh
# Qwen family: screen the two larger models, then bench and real repairs.
cd "$(dirname "$0")" || exit 1
export BENCH_BUDGET_USD=60
PY="$HOME/.cache/bedrock-model-bench/bin/python"
"$PY" screen.py --models qwen3-coder-480b,qwen3-235b --trials 2 --parallel 4
for m in qwen3-coder-480b qwen3-235b qwen3-coder-next qwen3-coder-30b; do
  (cd ../.. && PYTHONPATH="$PWD" "$PY" experiments/bedrock-model-bench/run_bench.py "$m" --trials 3 \
     > "experiments/bedrock-model-bench/results/bench-$m.log" 2>&1) &
done
wait
for m in qwen3-coder-480b qwen3-235b qwen3-coder-next qwen3-coder-30b; do
  "$PY" real_tasks.py "$m" --trials 2 > "results/real-$m.log" 2>&1 &
done
wait
cat results/real-qwen*.log
"$PY" report.py
