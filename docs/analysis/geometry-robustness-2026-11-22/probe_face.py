"""Run BRepCheck_Face's individual checks on a model's invalid faces."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import sweep
from build123d import Shape, Face
from OCP.BRepCheck import BRepCheck_Analyzer, BRepCheck_Face, BRepCheck_Status
from OCP.TopoDS import TopoDS
names = {v: k for k, v in BRepCheck_Status.__members__.items()}
rec = sweep.run_model(sys.argv[1], {}, check=False)
shape = rec["_shape"]
an = BRepCheck_Analyzer(shape.wrapped)
for f in shape.faces():
    if an.IsValid(f.wrapped):
        continue
    bf = BRepCheck_Face(TopoDS.Face_s(f.wrapped) if hasattr(TopoDS, "Face_s") else TopoDS.Face(f.wrapped))
    print("face", f.geom_type, tuple(round(c, 2) for c in f.center()), "wires", len(f.wires()), "area", round(f.area, 2))
    for name in ("IntersectWires", "ClassifyWires", "OrientationOfWires"):
        print("   ", name, names.get(getattr(bf, name)(), "?"))

# Pairs of wires on each invalid face that touch or cross.
for f in shape.faces():
    if an.IsValid(f.wrapped):
        continue
    ws = f.wires()
    bbs = [w.bounding_box() for w in ws]
    for i in range(len(ws)):
        for j in range(i + 1, len(ws)):
            a, b = bbs[i], bbs[j]
            if a.min.X > b.max.X + 1e-3 or b.min.X > a.max.X + 1e-3 or a.min.Y > b.max.Y + 1e-3 or b.min.Y > a.max.Y + 1e-3:
                continue
            d = ws[i].distance_to(ws[j])
            if d < 0.05:
                ei = [(e.geom_type.name, round(e.length, 3)) for e in ws[i].edges()][:6]
                ej = [(e.geom_type.name, round(e.length, 3)) for e in ws[j].edges()][:6]
                print(f"  wires {i} and {j} distance {d:.2e}; centres {tuple(round(c,2) for c in ws[i].center())} {tuple(round(c,2) for c in ws[j].center())}")
                print("     ", ei, "|", ej)
from OCP.BRep import BRep_Tool
for f in shape.faces():
    if an.IsValid(f.wrapped):
        continue
    et = max(BRep_Tool.Tolerance_s(e.wrapped) for e in f.edges())
    vt = max(BRep_Tool.Tolerance_s(v.wrapped) for v in f.vertices())
    print("max edge tolerance", et, "max vertex tolerance", vt, "face tol", BRep_Tool.Tolerance_s(f.wrapped))
    ws = f.wires(); ow = f.outer_wire()
    print("outer wire edges", len(ow.edges()), "inner wires", len(ws) - 1)
from OCP.BRepCheck import BRepCheck_Wire
from OCP.TopoDS import TopoDS_Edge
for f in shape.faces():
    if an.IsValid(f.wrapped):
        continue
    for k, w in enumerate(f.wires()):
        bw = BRepCheck_Wire(w.wrapped)
        e1, e2 = TopoDS_Edge(), TopoDS_Edge()
        st = bw.SelfIntersect(f.wrapped, e1, e2, False)
        if names.get(st) != "BRepCheck_NoError":
            E1, E2 = Shape.cast(e1), Shape.cast(e2)
            print("wire", k, names.get(st), "edges", E1.geom_type, tuple(round(c, 3) for c in E1.center()), round(E1.length, 4),
                  "|", E2.geom_type, tuple(round(c, 3) for c in E2.center()), round(E2.length, 4))
