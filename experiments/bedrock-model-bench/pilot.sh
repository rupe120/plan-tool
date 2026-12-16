#!/bin/sh
# Setups B, C, D on the three bugs with Kimi, Ergo and Qwen. The cap is re-read from pilot.cap
# before each bug, so it can be raised between bugs.
cd "$(dirname "$0")" || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
jq -s 'map(.cost)|add + 29.5' results/ledger.jsonl > pilot.cap
for task in caller-attribution self-reference report-deduplication; do
  "$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired before $task"; break; }
  echo "== $task"
  BENCH_BUDGET_USD=$(cat pilot.cap); export BENCH_BUDGET_USD
  PYTHONPATH="$PWD:$(cd ../.. && pwd)" "$PY" -u pilot.py "$task" || break
  echo "ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
done
