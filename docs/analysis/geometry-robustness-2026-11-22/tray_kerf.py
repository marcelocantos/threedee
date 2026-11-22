"""Kerf sweep over the dissection trays (the documented --kerf parameter).

Calls tray.build_print with the export and preview calls replaced by a
capture, for each dissection and kerf; the script's own fit check
(SystemExit) defines the accepted range.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "projects/dissections"))
import meshcheck as mc
import tray

captured = []
tray.export_stl = lambda shape, path, **kw: captured.append(shape)
tray.export_step = lambda *a, **k: None
tray.write_previews = lambda *a, **k: None
docs = {"dissections": json.loads((ROOT / "projects/dissections/pieces.json").read_text())["dissections"],
        "haberdasher": json.loads((ROOT / "projects/haberdasher/pieces.json").read_text())["dissections"]}
kerfs = [0.0, 0.01, 0.1, 0.2, 0.35, 0.5, 0.8, 1.2, 2.0]
for src, items in docs.items():
    for d in items:
        for k in kerfs:
            captured.clear()
            rec = {"source": src, "id": d["id"], "kerf": k}
            try:
                tray.build_print(d, kerf=k, preview=False, stem="x")
                shape = captured[0]
                rep = mc.check(shape, samples=300, seed=1)
                n = 1 + len(d["pieces"])
                rec.update(status="built", problems=mc.problems(rep, expect_solids=n),
                           wall=round(rep["thickness"]["min"], 3), gap=round(rep["gap"]["min"], 3))
            except SystemExit as e:
                rec.update(status="rejected", error=str(e))
            except Exception as e:  # noqa: BLE001
                rec.update(status="crashed", error=f"{type(e).__name__}: {e}"[:200])
            print(json.dumps(rec), flush=True)
