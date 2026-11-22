"""Near-degenerate inputs: epsilons removed or shrunk, tangencies nudged.

Each case builds the part script with overrides (or a one-line source patch)
and reports BREP validity, self-interference and mesh watertightness.
"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import sweep, meshcheck as mc
from OCP.BRepAlgoAPI import BRepAlgoAPI_Check

CASES = [
    ("bosch-adapter", {}), ("bosch-adapter", {"d": 0.0}), ("bosch-adapter", {"d": 1e-6}),
    ("bosch-adapter", {"d": 1e-4}), ("bosch-adapter", {"d": 0.01}),
    # Snap-tab blob centre at hslotmid + dot, radius dot: tangent to the tab slot's end plane.
    ("bosch-adapter", {"dot": 2.01}), ("bosch-adapter", {"dot": 1.99}),
    ("starlock-holders", {"e": 0.0}), ("starlock-holders", {"e": 1e-7}),
    # Rib radius r2 = 0.7 against a 1.4 mm body: the rib's top is tangent to the body's top.
    ("screw-box-partitions", {"r2": 0.7}), ("screw-box-partitions", {"r2": 0.69}), ("screw-box-partitions", {"r2": 0.71}),
    ("magnet-tube", {"wall": 1e-3}), ("magnet-tube", {"flare": 0.0}),
    ("nailgun-tip", {"Txy": 2.5}),  # W1 - 2*Txy = 0: zero-width cavity bottom
    ("led-stumps", {"spacing": 10}),  # stumps tangent to each other
    ("catflap-rpi", {"drop_r": 1e-4}),
]
for model, o in CASES:
    r = sweep.run_model(model, o, check=False)
    out = {"model": model, "overrides": o, "status": r["status"], "error": r.get("error")}
    if r["status"] == "built":
        s = r["_shape"]
        V, F = mc.mesh_from_shape(s, tolerance=r["_kw"].get("tolerance", 1e-3))
        m = mc.mesh_report(V, F)
        out.update(valid=s.is_valid, solids=len(s.solids()),
                   selfx=sum(not BRepAlgoAPI_Check(x.wrapped, True, True).IsValid() for x in s.solids()),
                   open_edges=m["boundary_edges"], nonmanifold=m["nonmanifold_edges"],
                   misoriented=m["misoriented_edges"], components=m["components"], volume=round(s.volume, 3))
    print(json.dumps(out), flush=True)
