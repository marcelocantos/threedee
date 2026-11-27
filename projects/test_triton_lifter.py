# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""The lifter's hex pocket is the 10 mm driver written next to it."""

from math import sqrt

import pytest

from triton_lifter import hex_driver_socket, round_driver_socket


def _spans(shape):
    box = shape.bounding_box()
    return sorted((box.max.X - box.min.X, box.max.Y - box.min.Y))


def test_hex_socket_is_ten_millimetres_across_the_flats_plus_clearance():
    # 10 mm is the driver size. 0.2 mm is the clearance written beside it.
    # A regular hexagon's across-corners span is 2/sqrt(3) times the flats.
    flats, corners = _spans(hex_driver_socket())
    assert flats == pytest.approx(10.2, abs=1e-6)
    assert corners == pytest.approx(2 * 10.2 / sqrt(3), abs=1e-6)


def test_round_socket_keeps_its_diameter_clearance():
    flats, _corners = _spans(round_driver_socket())
    assert flats == pytest.approx(10.4, abs=1e-6)
