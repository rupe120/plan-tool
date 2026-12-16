#!/bin/sh
# Items 1: detail by Qwen3 Coder 480B, then by Ergo, each built by Ergo. START = ledger total when the $25 task began.
cd "$(dirname "$0")/.." || exit 1
PY="$HOME/.cache/bedrock-model-bench/bin/python"
W=/private/var/folders/xn/rr2mj2bn27g626g7pqqjdndm0000gn/T/replay-9j2gc90m/w
for m in qwen3-coder-480b ergo-1.0; do
  PYTHONPATH="$PWD:$PWD/replay:$(cd ../.. && pwd)" "$PY" -u replay/arm_detail.py "$W" "$m" 302.93 20 2>&1 | grep -v "Updating files" | tee results/replay/arm-detail-$m.log
done
