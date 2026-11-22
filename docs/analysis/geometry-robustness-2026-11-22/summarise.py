"""Summarise sweep JSONL files: per model, runs by status and every judged violation."""
import glob, json, sys
from collections import Counter
for path in sorted(glob.glob(sys.argv[1] if len(sys.argv) > 1 else "results/sweep-*.jsonl")):
    recs = [json.loads(l) for l in open(path)]
    if not recs:
        continue
    model = recs[0]["model"]
    c = Counter(r["status"] for r in recs)
    print(f"## {model}: {len(recs)} runs {dict(c)}")
    for r in recs:
        p = r.get("problems") or []
        rep = r.get("report") or {}
        wall = rep.get("thickness", {}).get("min")
        if r["status"] == "crashed":
            print(f"   CRASH {r['overrides']}: {r['error'][:160]}")
        elif p or r.get("unrounded"):
            print(f"   {r['overrides']}: {p} {r.get('unrounded') or ''}")
