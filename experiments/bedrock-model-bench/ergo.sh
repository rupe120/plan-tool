#!/bin/sh
# Ergo 1.0: two attempts per real fix, then the repair loop on failures. $15 of new spend.
cd "$(dirname "$0")" || exit 1
while pgrep -f '^sh (repair|flow)[.]sh' >/dev/null; do sleep 30; done
PY="$HOME/.cache/bedrock-model-bench/bin/python"
"$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired, nothing run"; exit 1; }
BENCH_BUDGET_USD=$(jq -s 'map(.cost)|add + 14.5' results/ledger.jsonl)
export BENCH_BUDGET_USD
for t in 1 2; do
  BENCH_MAX_INPUT=6000000 BENCH_MAX_TURNS=120 "$PY" real_tasks.py ergo-1.0 --trials "$t" >> results/real-ergo-1.0.log 2>&1
  for task in caller-attribution self-reference report-deduplication; do
    d="results/real/ergo-1.0-$task-$t"
    [ -f "$d/result.json" ] && jq -e '(.passed|not) and ((.error//"")|test("budget cap|SSO")|not)' "$d/result.json" >/dev/null &&
      "$PY" repair.py "ergo-1.0-$task-$t" >> results/repair-ergo-1.0.log 2>&1
  done
  echo "trial $t done, ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
done
cat results/real-ergo-1.0.log results/repair-ergo-1.0.log
