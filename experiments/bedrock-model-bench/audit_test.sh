#!/bin/sh
# Cheap-auditor test across three plans, clean and flawed. $30 of new spend (results/budget_override.txt holds the absolute cap).
cd "$(dirname "$0")" || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
for task in caller-attribution self-reference report-deduplication; do
  "$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired before $task"; break; }
  echo "== $task"
  PYTHONPATH="$PWD:$(cd ../.. && pwd)" "$PY" -u audit_test.py "$task" || break
  echo "ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
done
