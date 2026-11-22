"""Which sub-shapes BRepCheck_Analyzer rejects, with their status, for a model."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import sweep
from build123d import Shape
from OCP.BRepCheck import BRepCheck_Analyzer, BRepCheck_Status
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE, TopAbs_VERTEX, TopAbs_SHELL, TopAbs_SOLID, TopAbs_WIRE
from OCP.TopExp import TopExp_Explorer
rec = sweep.run_model(sys.argv[1], {}, check=False)
shape = rec["_shape"]
an = BRepCheck_Analyzer(shape.wrapped)
names = {v: k for k, v in BRepCheck_Status.__members__.items()}
for kind, label in ((TopAbs_SOLID, "solid"), (TopAbs_SHELL, "shell"), (TopAbs_FACE, "face"), (TopAbs_WIRE, "wire"), (TopAbs_EDGE, "edge"), (TopAbs_VERTEX, "vertex")):
    exp = TopExp_Explorer(shape.wrapped, kind)
    bad = 0
    while exp.More():
        s = exp.Current()
        if not an.IsValid(s):
            bad += 1
            if bad <= 6:
                r = an.Result(s)
                sts = []
                sh = Shape.cast(s)
                print(label, tuple(round(c, 3) for c in sh.center()), getattr(sh, "geom_type", None), sts)
        exp.Next()
    print(label, "invalid:", bad)
