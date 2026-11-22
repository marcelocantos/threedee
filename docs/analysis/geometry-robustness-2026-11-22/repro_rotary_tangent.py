"""rotary-bearing: the recess corners are tangent to the ring cut.

radius = sqrt(2) * hw + corner_radius is exactly the reach of the rounded
recess's corner arcs, so at z = 2t the material between the recess and the
ring cut narrows to zero width at four points. Builds the part as shipped
and with the ring cut moved 0.05 mm (out, and in), and prints the mesh's
open edges for each.
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import meshcheck as mc
src = (Path(__file__).resolve().parents[3] / "projects/rotary_bearing.py").read_text()
src = src.split("import export_part")[0]
needle = "    cut_outer = Pos(0, 0, t) * Cylinder(\n        radius=radius,"
assert needle in src
for label, delta in (("as shipped", 0.0), ("ring cut +0.05", 0.05), ("ring cut -0.05", -0.05)):
    g = {}
    exec(src.replace(needle, needle.replace("radius=radius,", f"radius=radius + {delta},")), g)
    shape = g["result"]
    hw = (153 + 0.6) / 2 - 5
    reach = math.sqrt(2) * (hw) + 5
    V, F = mc.mesh_from_shape(shape)
    m = mc.mesh_report(V, F)
    print(f"{label:16s} corner reach {reach:.4f}  ring {math.sqrt(2) * hw + 5 + delta:.4f}  "
          f"open edges {m['boundary_edges']}  euler {m['euler']}  valid {shape.is_valid}")
