#!/bin/sh
# Follow-up rounds for failed attempts, $25 of new spend. Trial by trial so the cap trims evenly.
cd "$(dirname "$0")" || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
BENCH_BUDGET_USD=$(jq -s 'map(.cost)|add + 24.5' results/ledger.jsonl)
export BENCH_BUDGET_USD
for t in 1 2 3; do
  "$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired before trial $t"; break; }
  for m in qwen3-coder-480b kimi-k2.5 gpt-oss-120b; do
    ( for task in caller-attribution self-reference report-deduplication; do
        d="results/real/$m-$task-$t"
        # only attempts that ran to their own end and did not pass
        [ -f "$d/result.json" ] && jq -e '(.passed|not) and ((.error//"")|test("budget cap|SSO")|not)' "$d/result.json" >/dev/null &&
          "$PY" repair.py "$m-$task-$t"
      done ) >> "results/repair-$m.log" 2>&1 &
  done
  wait
  echo "trial $t done, ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
done
