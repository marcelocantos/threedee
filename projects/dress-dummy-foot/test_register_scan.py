# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""A bad board-plane fit refuses before any mesh is written.

The ceiling is the literal below. It is not the RMS of the cloud under test.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import register_scan  # noqa: E402

# mm. A flat synthetic board is under this. A plane shifted off itself is not.
BOARD_RMS_CEILING_MM = 1.0
FIXTURE = HERE / "fixtures" / "board-plane.json"


def _points():
    return np.array(json.loads(FIXTURE.read_text()), float)


def test_ceiling_is_the_test_literal():
    assert register_scan.BOARD_RMS_CEILING_MM == BOARD_RMS_CEILING_MM


def test_a_flat_board_is_under_the_ceiling():
    assert register_scan.plane_rms(_points()) < BOARD_RMS_CEILING_MM


def test_a_shifted_board_plane_raises_and_writes_nothing(tmp_path):
    shifted = _points()
    shifted[::2, 2] += 4.0
    assert register_scan.plane_rms(shifted) > BOARD_RMS_CEILING_MM
    dest = tmp_path / "scan-registered.stl"
    with pytest.raises(SystemExit, match="board plane"):
        register_scan.commit_board(shifted, lambda: dest.write_text("mesh"))
    assert not dest.exists()
