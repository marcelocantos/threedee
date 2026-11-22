"""Calibrate meshcheck on shapes whose answers are known by construction."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from build123d import *
import meshcheck as mc

cases = {
    # 0.6 mm plate: thickness 0.6 everywhere on the big faces.
    "plate_0.6": (Box(20, 20, 0.6), 1, 0.6),
    # Tube, wall 0.5 (r 9.5 outer, 9 inner).
    "tube_wall_0.5": (Cylinder(9.5, 10) - Cylinder(9, 12), 1, 0.5),
    # Two boxes sharing a face: fused should be one valid solid.
    "coincident_face_fuse": (Box(10, 10, 10) + Pos(10, 0, 0) * Box(10, 10, 10), 1, None),
    # Two boxes touching along an edge only: non-manifold result.
    "edge_touch": (Box(10, 10, 10) + Pos(10, 10, 0) * Box(10, 10, 10), None, None),
    # Tangent cylinder on a plate top (screw-box rib pattern).
    "tangent_cyl": (Pos(0, 0, -0.7) * Box(20, 20, 1.4) + Pos(0, 0, 0) * Rot(90, 0, 0) * Cylinder(0.7, 20), 1, None),
    # Overlapping compound.
    "overlap_compound": (Compound(children=[Box(10, 10, 10), Pos(5, 0, 0) * Box(10, 10, 10)]), 2, None),
}
for name, (shape, n, wall) in cases.items():
    rep = mc.check(shape, samples=1500, seed=1)
    print(name, json.dumps({k: rep[k] for k in rep}, default=str)[:900])
    print("   problems:", mc.problems(rep, expect_solids=n))
