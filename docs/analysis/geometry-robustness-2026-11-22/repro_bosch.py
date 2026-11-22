"""bosch-adapter: tab tangency and the epsilon d.

1. The snap-tab blob (radius dot, centre hslotmid + dot) is tangent to the
   tab slot's end plane at hslotmid for every dot, so the shipped solid
   fails BRepAlgoAPI_Check (self-intersection). Moving the tab centre by
   +-0.05 mm (a source patch) shows whether that is the cause.
2. The shipped d = 0.001 against d in {0, 1e-6, 1e-5, 1e-4, 3e-4, 3e-3, 0.01}.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import meshcheck as mc
from OCP.BRepAlgoAPI import BRepAlgoAPI_Check
src = (Path(__file__).resolve().parents[3] / "projects/bosch_adapter.py").read_text().split("import export_part")[0]
needle = "Pos(0, -rslotmid - 0.3, hslotmid + dot)"
assert needle in src


def judge(label, code):
    g = {}
    exec(code, g)
    s = g["result"]
    V, F = mc.mesh_from_shape(s)
    m = mc.mesh_report(V, F)
    selfx = sum(not BRepAlgoAPI_Check(x.wrapped, True, True).IsValid() for x in s.solids())
    print(f"{label:28s} solids {len(s.solids())} volume {s.volume:9.1f} valid {s.is_valid} self-intersecting {selfx} "
          f"open {m['boundary_edges']} non-manifold {m['nonmanifold_edges']}")


judge("as shipped", src)
for dz in (0.05, -0.05):
    judge(f"tab moved {dz:+}", src.replace(needle, f"Pos(0, -rslotmid - 0.3, hslotmid + dot + {dz})"))
for d in (0.0, 1e-6, 1e-5, 1e-4, 3e-4, 3e-3, 0.01):
    judge(f"d = {d:g}", src.replace("d = 0.001\n", f"d = {d!r}\n"))
