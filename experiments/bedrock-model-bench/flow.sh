#!/bin/sh
# Full plan-tool flow on caller attribution, $20 of new spend, after the Ergo run.
cd "$(dirname "$0")" || exit 1
while pgrep -f '^sh (repair|ergo)\.sh' >/dev/null; do sleep 30; done
PY="$HOME/.cache/bedrock-model-bench/bin/python"
"$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired, nothing run"; exit 1; }
BENCH_BUDGET_USD=$(jq -s 'map(.cost)|add + 16.5' results/ledger.jsonl)
export BENCH_BUDGET_USD
PYTHONPATH="$PWD:$(cd ../.. && pwd)" "$PY" -u flow.py
echo "ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
