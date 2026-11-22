#!/bin/bash
# Default build of every registered model through the validator.
cd "$(dirname "$0")"
out=results/defaults-all.jsonl; : > "$out"
for m in $(uv run --frozen --offline --project ../../.. python -c "import sweep; print(' '.join(sweep.MODELS))"); do
  uv run --frozen --offline --project ../../.. python sweep.py "$m" --default --samples 3000 --json "$out" 2>&1 | tail -1 | sed "s/^/$m /"
done
