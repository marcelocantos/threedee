"""Locate the open edges in rotary-bearing's exported STL."""
import sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import sweep, meshcheck as mc
rec = sweep.run_model(sys.argv[1] if len(sys.argv) > 1 else "rotary-bearing", {}, check=False)
shape, kw = rec["_shape"], rec["_kw"]
for tol in (kw.get("tolerance", 1e-3), 1e-2, 1e-4):
    V, F = mc.mesh_from_shape(shape, tolerance=tol)
    d = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    u = np.sort(d, axis=1)
    keys, cnt = np.unique(u, axis=0, return_counts=True)
    open_e = keys[cnt == 1]
    print("tol", tol, "triangles", len(F), "open edges", len(open_e))
    for a, b in open_e[:8]:
        print("   ", V[a].round(4), V[b].round(4), "len", round(float(np.linalg.norm(V[a]-V[b])), 6))
