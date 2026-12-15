#!/bin/sh
# Cheap-auditor test, $25 of new spend.
cd "$(dirname "$0")" || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
BENCH_BUDGET_USD=$(jq -s 'map(.cost)|add + 24.5' results/ledger.jsonl); export BENCH_BUDGET_USD
for task in report-deduplication caller-attribution self-reference; do
  "$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired before $task"; break; }
  echo "== $task"
  PYTHONPATH="$PWD:$(cd ../.. && pwd)" "$PY" -u auditor.py "$task" || break
  echo "ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
done
