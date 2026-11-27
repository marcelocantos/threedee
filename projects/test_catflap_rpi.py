# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""The camera bore and square recess use the same frame as the camera screws."""

import pytest

import catflap_rpi as part


def _bounds(shape):
    box = shape.bounding_box()
    return (box.min.X, box.max.X, box.min.Y, box.max.Y, box.min.Z, box.max.Z)


def test_camera_bore_and_recess_sit_on_the_screw_frame():
    # OpenSCAD cylinder(h=7) translated by z=-7.5 spans z -7.5 to -0.5.
    # OpenSCAD cube([9, 9, 1]) translated by (0, 0, -3.5) spans that corner.
    # The screws beside them already use that frame: local z -9 to -1.
    bore = _bounds(part.camera_bore_local)
    square = _bounds(part.camera_sq_local)
    screws = _bounds(part.camera_screws_local)

    assert bore[0] == pytest.approx(-10.5 / 2)
    assert bore[1] == pytest.approx(10.5 / 2)
    assert bore[2] == pytest.approx(-10.5 / 2)
    assert bore[3] == pytest.approx(10.5 / 2)
    assert bore[4] == pytest.approx(-7.5)
    assert bore[5] == pytest.approx(-0.5)
    assert square == pytest.approx((0, 9, 0, 9, -3.5, -2.5))
    assert screws[4] == pytest.approx(-9)
    assert screws[5] == pytest.approx(-1)
