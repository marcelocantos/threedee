# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Separate stumps must not be exported touching or overlapping."""

import pytest

from shape_exec import load_shape, mesh_counts


def test_shipped_stumps_are_separate_manifold_bodies():
    shape = load_shape("projects/led_stumps.py")
    assert len(shape.solids()) == 14
    boundary, nonmanifold, _collapsed = mesh_counts(shape)
    assert boundary == 0
    assert nonmanifold == 0


def test_tangent_spacing_is_not_exported():
    with pytest.raises(ValueError, match="spacing"):
        load_shape("projects/led_stumps.py", {"spacing": 10})


def test_overlapping_spacing_is_not_exported():
    with pytest.raises(ValueError, match="spacing"):
        load_shape("projects/led_stumps.py", {"spacing": 9})
