#!/bin/sh
# The plan-tool flow on the other two bugs, $15 of new spend shared, one after the other.
cd "$(dirname "$0")" || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
BENCH_BUDGET_USD=$(jq -s 'map(.cost)|add + 14.5' results/ledger.jsonl)
export BENCH_BUDGET_USD
for task in self-reference report-deduplication; do
  "$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired before $task"; break; }
  echo "== $task"
  PYTHONPATH="$PWD:$(cd ../.. && pwd)" "$PY" -u flow.py "$task"
  echo "ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
done
