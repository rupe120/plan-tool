#!/bin/sh
# Arm 1 of the seed-to-implementation replay, $40 of new spend.
cd "$(dirname "$0")/.." || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
"$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired"; exit 1; }
BENCH_BUDGET_USD=$(jq -s --argjson x "${EXTRA:-39.5}" 'map(.cost)|add + $x' results/ledger.jsonl); export BENCH_BUDGET_USD
echo "cap $BENCH_BUDGET_USD"
PYTHONPATH="$PWD:$PWD/replay:$(cd ../.. && pwd)" "$PY" -u replay/replay.py "$@"
echo "ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
