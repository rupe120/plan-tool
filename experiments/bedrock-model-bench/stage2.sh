#!/bin/sh
# Finalists through plan-tool's bench matrix, one process per model. model:trials
cd "$(dirname "$0")/../.." || exit 1
for spec in kimi-k2.5:3 glm-5:3 minimax-m2.5:3 ergo-1.0:2 claude-sonnet-4.6:2 claude-haiku-4.5:2 kimi-k3:1; do
  PYTHONPATH="$PWD" "$HOME/.cache/bedrock-model-bench/bin/python" experiments/bedrock-model-bench/run_bench.py \
    "${spec%:*}" --trials "${spec#*:}" > "experiments/bedrock-model-bench/results/bench-${spec%:*}.log" 2>&1 &
done
wait
for f in experiments/bedrock-model-bench/results/bench-*.log; do echo "$f: $(tail -1 "$f")"; done
