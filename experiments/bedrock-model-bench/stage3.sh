#!/bin/sh
# Real backlog repairs. model:trials
cd "$(dirname "$0")" || exit 1
for spec in kimi-k2.5:3 glm-5:3 minimax-m2.5:3 gpt-oss-120b:3 claude-sonnet-4.6:1 kimi-k3:1; do
  "$HOME/.cache/bedrock-model-bench/bin/python" real_tasks.py "${spec%:*}" --trials "${spec#*:}" > "results/real-${spec%:*}.log" 2>&1 &
done
( cd ../.. && PYTHONPATH="$PWD" "$HOME/.cache/bedrock-model-bench/bin/python" experiments/bedrock-model-bench/run_bench.py gpt-oss-120b --trials 3 \
    > experiments/bedrock-model-bench/results/bench-gpt-oss-120b.log 2>&1 ) &
wait
cat results/real-*.log; tail -1 results/bench-gpt-oss-120b.log
