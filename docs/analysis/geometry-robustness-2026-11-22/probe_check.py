"""Print BRepAlgoAPI_Check faults (status, sub-shape location) for a model."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import sweep
from build123d import Shape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Check
from OCP.BOPAlgo import BOPAlgo_CheckStatus
model = sys.argv[1]
rec = sweep.run_model(model, {}, check=False)
shape = rec["_shape"]
names = {v: k for k, v in BOPAlgo_CheckStatus.__members__.items()}
for i, s in enumerate(shape.solids()):
    chk = BRepAlgoAPI_Check(s.wrapped, True, True)
    print("solid", i, "valid", chk.IsValid())
    for r in chk.Result():
        st = r.GetCheckStatus()
        subs = [Shape.cast(x) for x in r.GetFaultyShapes1()]
        print("  ", names.get(st, st), [(type(x).__name__, tuple(round(c, 3) for c in x.center()), getattr(x, 'geom_type', None)) for x in subs])
