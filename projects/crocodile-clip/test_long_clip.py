# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""The long clip refuses an open weld, a period past the ceiling, or a split splice.

The periodicity ceiling is this literal. It is not the error a run just printed.
The long module imports manifold3d, which this environment does not ship, so
these tests stay on the gate module and on the source of the bed-fit count.
"""

import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clip_gates  # noqa: E402

# Reviewed ceiling, mm³. Not taken from a measured symmetric difference.
PERIODICITY_CEILING_MM3 = 1.0


def test_periodicity_ceiling_is_the_test_literal():
    assert clip_gates.PERIODICITY_CEILING_MM3 == PERIODICITY_CEILING_MM3
    clip_gates.require_periodicity(PERIODICITY_CEILING_MM3)
    with pytest.raises(SystemExit, match="periodicity error"):
        clip_gates.require_periodicity(PERIODICITY_CEILING_MM3 + 1e-9)


def test_a_split_splice_is_refused():
    clip_gates.require_one_component(1, 1)
    with pytest.raises(SystemExit, match="extra components"):
        clip_gates.require_one_component(2, 1)
    with pytest.raises(SystemExit, match="extra components"):
        clip_gates.require_one_component(1, 2)


def test_an_open_weld_writes_no_mesh(tmp_path):
    dest = tmp_path / "open.stl"
    written = []

    def write(path, V, F):
        written.append(path)
        path.write_bytes(b"stl")

    V = np.zeros((3, 3))
    F = np.array([[0, 1, 2]])
    with pytest.raises(SystemExit, match="not closed"):
        clip_gates.commit_mesh(dest, "box", V, F, -1, False, write)
    assert written == []
    assert not dest.exists()


def test_bed_fit_uses_the_spliced_jaws():
    src = (HERE / "crocodile_clip_long.py").read_text()
    body = src.split("def max_n_for_open_angle", 1)[1].split("\ndef ", 1)[0]
    assert "splice(" in body
    assert "extent_clouds(" not in body


def test_main_refuses_before_it_writes_a_mesh():
    src = (HERE / "crocodile_clip_long.py").read_text()
    main = src.split("def main", 1)[1]
    assert main.index("require_periodicity") < main.index("commit_mesh")
    assert main.index("require_one_component") < main.index("commit_mesh")
    assert "write_stl(" not in main
