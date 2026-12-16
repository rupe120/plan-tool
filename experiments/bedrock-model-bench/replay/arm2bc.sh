#!/bin/sh
# Arms 2b and 2c: Qwen3 Coder 480B, then Kimi K3, build arm 1's plan. Absolute cap in results/budget_override.txt.
cd "$(dirname "$0")/.." || exit 1
W=/private/var/folders/xn/rr2mj2bn27g626g7pqqjdndm0000gn/T/replay-9j2gc90m/w
sh replay/arm2.sh "$W" qwen3-coder-480b arm2b-qwen 2>&1 | tee results/replay/arm2b-qwen.log
sh replay/arm2.sh "$W" kimi-k3 arm2c-kimi-k3 2>&1 | tee results/replay/arm2c-kimi-k3.log
