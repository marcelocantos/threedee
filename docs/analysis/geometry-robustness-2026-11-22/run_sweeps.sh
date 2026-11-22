#!/bin/bash
# Seeded sweeps: one-at-a-time at +-25 % and N random multi-parameter sets.
# usage: run_sweeps.sh SEED N model...
cd "$(dirname "$0")"
seed=$1; n=$2; shift 2
for m in "$@"; do
  out=results/sweep-$m-s$seed.jsonl; : > "$out"
  uv run --frozen --offline --project ../../.. python sweep.py "$m" --oat --n "$n" --seed "$seed" \
     --samples 300 --json "$out" > results/sweep-$m-s$seed.log 2>&1
  echo "$m done: $(wc -l < "$out") runs"
done
