#!/bin/sh
# Three finished attempts per real fix for the four leading models, $30 of new spend.
cd "$(dirname "$0")" || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
# set aside attempts that stopped at a runner limit or the cap, so they run again
mkdir -p results/real-cut-off
for d in results/real/claude-sonnet-4.6-* results/real/kimi-* results/real/glm-5-*; do
  if [ -f "$d/result.json" ] && jq -e '(.error//"")|test("limit|budget cap|turns")' "$d/result.json" >/dev/null; then
    rm -rf "results/real-cut-off/$(basename "$d")"; mv "$d" results/real-cut-off/
  fi
done
# 29, not 30: calls already in flight when the cap is reached still finish
BENCH_BUDGET_USD=$(jq -s 'map(.cost)|add + 29' results/ledger.jsonl)
export BENCH_BUDGET_USD BENCH_MAX_INPUT=6000000 BENCH_MAX_TURNS=120
echo "cap (ledger total): $BENCH_BUDGET_USD"
for t in 1 2 3; do
  # an expired login would record every remaining attempt as a model failure
  "$PY" -c 'import boto3; boto3.Session(profile_name="sandbox-bedrock", region_name="us-east-1").client("sts").get_caller_identity()' >/dev/null 2>&1 || { echo "login expired before round $t"; break; }
  for m in claude-sonnet-4.6 kimi-k3 kimi-k2.5 glm-5; do
    "$PY" real_tasks.py "$m" --trials "$t" >> "results/balance-$m.log" 2>&1 &
  done
  wait
  echo "round $t done, ledger total $(jq -s 'map(.cost)|add' results/ledger.jsonl)"
done
