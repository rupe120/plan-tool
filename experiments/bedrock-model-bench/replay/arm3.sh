#!/bin/sh
# Arm 3: Sonnet plans, Ergo builds. Absolute cap in results/budget_override.txt.
cd "$(dirname "$0")/.." || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
"$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired"; exit 1; }
PYTHONPATH="$PWD:$PWD/replay:$(cd ../.. && pwd)" "$PY" -u replay/arm3.py "$@"
echo "ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
