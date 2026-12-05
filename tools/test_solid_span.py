# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""The default gate's foot and thumb-release solids are checked before export.

The expected millimetres are literals in this file. They are not read back
from a solid this test builds.
"""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "projects"))
import export_part  # noqa: E402

# Frozen tripwire. Not computed from a rebuilt solid.
FOOT_THICKNESS_MM = 9.5
FOOT_LENGTH_MM = 267.4
THUMB_THICKNESS_MM = 9.66
THUMB_PLAN_LENGTH_MM = 15.078


def test_a_wrong_foot_thickness_is_a_system_exit_even_under_optimize():
    code = textwrap.dedent(
        """
        import export_part
        export_part.require_span(1.0, 267.4, 9.5, 267.4, what="foot")
        """
    )
    completed = subprocess.run(
        [sys.executable, "-O", "-c", code],
        check=False,
        capture_output=True,
        text=True,
        cwd=ROOT / "projects",
    )
    assert completed.returncode != 0
    assert "foot thickness" in completed.stderr


def test_foot_length_outside_the_one_millimetre_window_exits():
    with pytest.raises(SystemExit, match="foot length"):
        export_part.require_span(FOOT_THICKNESS_MM, FOOT_LENGTH_MM + 1.01, FOOT_THICKNESS_MM, FOOT_LENGTH_MM, what="foot")


def test_a_matching_span_passes():
    export_part.require_span(FOOT_THICKNESS_MM, FOOT_LENGTH_MM, FOOT_THICKNESS_MM, FOOT_LENGTH_MM, what="foot")


def test_generators_check_the_solid_before_they_write():
    foot = (ROOT / "projects/dress-dummy-foot/dress_dummy_foot.py").read_text()
    thumb = (ROOT / "projects/crocodile-clip/thumb_release.py").read_text()
    assert f"total_thickness = {FOOT_THICKNESS_MM}" in foot
    assert f"length = {FOOT_LENGTH_MM}" in foot
    assert foot.index("require_span") < foot.index("export_stl")
    source = Path(export_part.require_span.__code__.co_filename).read_text()
    body = source.split("def require_span", 1)[1].split("\ndef ", 1)[0]
    assert "assert " not in body
    assert thumb.index("require_span") < thumb.index("export_stl")
    assert "TOOTH_Z" in thumb
    assert str(THUMB_THICKNESS_MM) in thumb
    assert f"THUMB_PLAN_LENGTH_MM = {THUMB_PLAN_LENGTH_MM}" in thumb
