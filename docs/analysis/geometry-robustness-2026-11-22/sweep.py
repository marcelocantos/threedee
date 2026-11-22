# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Seeded parameter sweeps over the part scripts (analysis tool).

Each part script is executed whole, unchanged except that chosen top-level
numeric assignments are replaced by swept values. A stand-in ``export_part``
module records the shapes the script would export instead of writing them,
so the validator sees exactly what the script would hand to the STL writer,
with the script's own STL tolerances. The script's own ``ValueError`` guards
define the accepted range: a parameter set the script rejects is recorded as
``rejected``, and only accepted sets are judged.

    python sweep.py <model> [--seed S] [--n N] [--scale 0.25] [--oat]
                    [--set name=value ...] [--samples K] [--json out.jsonl]
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import random
import sys
import tempfile
import time
import traceback
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import meshcheck  # noqa: E402

# Model registry: script, argv, which export is the printable part (index of
# the STL export call), and parameters never swept (guard thresholds, bed and
# material constants, masses: not geometry inputs).
MODELS = {
    "baby-gate-latch": ("projects/baby_gate_latch.py", [], 0),
    "bosch-adapter": ("projects/bosch_adapter.py", [], 0),
    "catflap-rpi": ("projects/catflap_rpi.py", [], 0),
    "led-stumps": ("projects/led_stumps.py", [], 0),
    "machinist-square-mount": ("projects/machinist_square_mount.py", [], 0),
    "magnet-tube": ("projects/magnet_tube.py", [], 0),
    "nailgun-tip": ("projects/nailgun_tip.py", [], 0),
    "rotary-bearing": ("projects/rotary_bearing.py", [], 0),
    "router-bit-rack": ("projects/router_bit_rack.py", [], 0),
    "screw-box-partitions": ("projects/screw_box_partitions.py", [], 0),
    "starlock-holders": ("projects/starlock_holders.py", [], 0),
    "triton-lifter": ("projects/triton_lifter.py", [], 0),
    "ring-hook": ("projects/trolley-key/ring_hook.py", ["--no-preview"], 0),
    "scale-rails": ("projects/scale-rails/scale_rails.py", ["--no-preview"], 0),
    "puzzle-tray": ("projects/puzzle-tray/puzzle_tray.py", ["--no-preview"], 0),
    "express-1m2-stand": ("projects/express-1m2-stand/express_1m2_stand.py", ["--no-preview", "--no-standin"], 0),
    "mixer-stand": ("projects/mixer-stand/mixer_stand.py", ["--no-preview", "--no-standin"], 0),
}

NEVER = {"bed_size", "pla", "drive_mass", "body_mass", "exclude_x", "exclude_y", "exclude_margin",
         "min_margin", "min_bearing", "min_hook", "min_wall_left", "min_cavity", "min_pocket"}
COUNTS = {"grid", "grid_cols", "grid_rows", "window_count", "base_window_count"}


def numeric_params(tree):
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            v = node.value
            neg = False
            if isinstance(v, ast.UnaryOp) and isinstance(v.op, ast.USub):
                v, neg = v.operand, True
            if isinstance(v, ast.Constant) and type(v.value) in (int, float):
                val = -v.value if neg else v.value
                out[node.targets[0].id] = val
    return out


def patched_tree(tree, overrides):
    tree = ast.parse(ast.unparse(tree))
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in overrides:
                node.value = ast.Constant(overrides[name])
    return ast.fix_missing_locations(tree)


class Captured(Exception):
    pass


def run_model(model, overrides, samples=1500, seed=0, check=True):
    script, argv, stl_index = MODELS[model]
    path = ROOT / script
    tree = ast.parse(path.read_text())
    code = compile(patched_tree(tree, overrides), str(path), "exec")
    stls = []
    fake = types.ModuleType("export_part")
    fake.export_stl = lambda shape, p, **kw: stls.append((p, shape, kw))
    fake.export_step = lambda *a, **k: None
    fake.preview = lambda *a, **k: None
    sys.modules["export_part"] = fake
    old_argv, old_cwd, old_path = sys.argv, os.getcwd(), list(sys.path)
    rec = {"model": model, "overrides": overrides}
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            sys.argv = [str(path)] + argv
            sys.path.insert(0, str(path.parent))
            os.chdir(tmp)
            g = {"__name__": "__main__", "__file__": str(path)}
            exec(code, g)
            rec["status"] = "built"
            if g.get("unrounded"):
                rec["unrounded"] = list(g["unrounded"])
        except ValueError as e:
            rec["status"] = "rejected"
            rec["error"] = str(e)[:300]
        except Exception as e:  # noqa: BLE001 - a crash is a finding
            rec["status"] = "crashed"
            rec["error"] = f"{type(e).__name__}: {e}"[:300]
            rec["trace"] = traceback.format_exc()[-1500:]
        finally:
            sys.argv, sys.path[:] = old_argv, old_path
            os.chdir(old_cwd)
    rec["build_s"] = round(time.time() - t0, 2)
    if rec["status"] == "built":
        if len(stls) <= stl_index:
            rec["status"] = "no-export"
            return rec
        name, shape, kw = stls[stl_index]
        rec["stl"] = name
        rec["_shape"], rec["_kw"] = shape, kw
        if check:
            t1 = time.time()
            rep = meshcheck.check(shape, seed=seed, samples=samples,
                                  tolerance=kw.get("tolerance", 1e-3))
            rec["report"] = rep
            rec["check_s"] = round(time.time() - t1, 2)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=0, help="random multi-parameter samples")
    ap.add_argument("--scale", type=float, default=0.25, help="relative perturbation half-width")
    ap.add_argument("--prob", type=float, default=0.35, help="chance each parameter is perturbed")
    ap.add_argument("--oat", action="store_true", help="one-at-a-time at 1-scale and 1+scale")
    ap.add_argument("--default", action="store_true", help="build the default once")
    ap.add_argument("--set", action="append", default=[], help="name=value override for every run")
    ap.add_argument("--only", default="", help="comma list of parameters to sweep")
    ap.add_argument("--samples", type=int, default=1500)
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    script = ROOT / MODELS[a.model][0]
    params = numeric_params(ast.parse(script.read_text()))
    fixed = {}
    for s in a.set:
        k, v = s.split("=", 1)
        fixed[k] = ast.literal_eval(v)
    sweepable = {k: v for k, v in params.items() if k not in NEVER and k not in fixed}
    if a.only:
        sweepable = {k: v for k, v in sweepable.items() if k in a.only.split(",")}

    def perturb(name, val, f):
        if name in COUNTS:
            return max(1, int(round(val * f))) if val else val
        if val == 0:
            return val
        x = val * f
        return round(x, 4)

    plans = []
    if a.default or (not a.n and not a.oat):
        plans.append(dict(fixed))
    if a.oat:
        for k, v in sweepable.items():
            for f in (1 - a.scale, 1 + a.scale):
                o = dict(fixed)
                o[k] = perturb(k, v, f)
                if o[k] != v:
                    plans.append(o)
    rng = random.Random(a.seed)
    for _ in range(a.n):
        o = dict(fixed)
        for k, v in sweepable.items():
            if rng.random() < a.prob:
                o[k] = perturb(k, v, rng.uniform(1 - a.scale, 1 + a.scale))
        plans.append(o)

    out = open(a.json, "a") if a.json else None
    for i, o in enumerate(plans):
        rec = run_model(a.model, o, samples=a.samples, seed=a.seed + i)
        rec["seed"] = a.seed
        rec["index"] = i
        if "report" in rec:
            rec["problems"] = meshcheck.problems(rec["report"])
        line = json.dumps({k: v for k, v in rec.items() if not k.startswith("_")}, default=str)
        if out:
            out.write(line + "\n")
            out.flush()
        brief = {k: rec.get(k) for k in ("index", "status", "build_s", "check_s", "problems", "error", "unrounded")}
        if "report" in rec:
            r = rec["report"]
            brief["solids"] = r["brep"]["solids"]
            brief["wall_min"] = round(r.get("thickness", {}).get("min", math.inf), 3)
            brief["gap_min"] = round(r.get("gap", {}).get("min", math.inf), 3)
        print(json.dumps({"overrides": o, **brief}, default=str), flush=True)


if __name__ == "__main__":
    main()
