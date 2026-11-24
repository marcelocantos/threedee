# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Run a part script and return the shape it would export.

The script is executed the way ``make`` runs it, with ``export_part``
replaced so nothing is written. Overrides replace top-level numeric
assignments; they are how a test reaches a parameter the script accepts
by having no guard.
"""

from __future__ import annotations

import ast
import os
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import build123d
from OCP.BOPAlgo import BOPAlgo_CheckStatus
from OCP.BRepAlgoAPI import BRepAlgoAPI_Check

ROOT = Path(__file__).resolve().parents[1]


def load_shape(relative, overrides=None, replacements=None):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT) or path.suffix != ".py":
        raise ValueError(f"script must be a file inside the repository, got {relative}")
    text = path.read_text()
    for old, new in replacements or ():
        count = text.count(old)
        if count != 1:
            raise ValueError(f"{relative} contains {old!r} {count} times")
        text = text.replace(old, new, 1)
    tree = ast.parse(text)
    if overrides:
        found = set()
        for node in tree.body:
            if (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in overrides
            ):
                node.value = ast.Constant(overrides[node.targets[0].id])
                found.add(node.targets[0].id)
        missing = set(overrides) - found
        if missing:
            raise ValueError(f"{relative} has no top-level assignment for {sorted(missing)}")
        ast.fix_missing_locations(tree)
    fake = types.ModuleType("export_part")
    fake.export_stl = lambda *args, **kwargs: None
    fake.export_step = lambda *args, **kwargs: None
    fake.preview = lambda *args, **kwargs: None
    previous = sys.modules.get("export_part")
    sys.modules["export_part"] = fake
    globals_ = {"__name__": "__main__", "__file__": str(path)}
    previous_cwd = os.getcwd()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            sys.path.insert(0, str(path.parent))
            exec(compile(tree, str(path), "exec"), globals_)
    finally:
        os.chdir(previous_cwd)
        if sys.path and sys.path[0] == str(path.parent):
            sys.path.pop(0)
        if previous is None:
            sys.modules.pop("export_part", None)
        else:
            sys.modules["export_part"] = previous
    if "result" not in globals_:
        raise ValueError(f"{relative} did not build result")
    return globals_["result"]


def mesh_counts(shape):
    """Boundary, non-manifold and collapsed edges of the script's own STL."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "part.stl"
        build123d.export_stl(shape, str(path))
        data = path.read_bytes()
    count = int(np.frombuffer(data[80:84], dtype="<u4")[0])
    record = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    triangles = np.frombuffer(data, dtype=record, count=count, offset=84)["v"].reshape(-1, 3)
    _vertices, inverse = np.unique(triangles, axis=0, return_inverse=True)
    faces = inverse.reshape(-1, 3)
    collapsed = (faces[:, 0] == faces[:, 1]) | (faces[:, 1] == faces[:, 2]) | (faces[:, 0] == faces[:, 2])
    whole = faces[~collapsed]
    directed = np.concatenate([whole[:, [0, 1]], whole[:, [1, 2]], whole[:, [2, 0]]])
    undirected = np.sort(directed, axis=1)
    key = undirected[:, 0].astype(np.int64) * (len(_vertices) + 1) + undirected[:, 1]
    _unique, counts = np.unique(key, return_counts=True)
    return int(np.sum(counts == 1)), int(np.sum(counts > 2)), int(collapsed.sum())


def self_intersect_faults(shape):
    """How many BRepAlgoAPI_Check faults are a solid self-intersection."""
    found = 0
    for solid in shape.solids():
        check = BRepAlgoAPI_Check(solid.wrapped, False, True)
        if check.IsValid():
            continue
        for result in check.Result():
            if result.GetCheckStatus() == BOPAlgo_CheckStatus.BOPAlgo_SelfIntersect:
                found += 1
    return found
