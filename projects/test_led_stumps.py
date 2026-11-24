# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Separate stumps must not be exported touching or overlapping."""

from shape_exec import load_shape, mesh_counts


def test_shipped_stumps_are_separate_manifold_bodies():
    shape = load_shape("projects/led_stumps.py")
    assert len(shape.solids()) == 14
    boundary, nonmanifold, _collapsed = mesh_counts(shape)
    assert boundary == 0
    assert nonmanifold == 0


def test_tangent_spacing_is_not_exported():
    try:
        shape = load_shape("projects/led_stumps.py", {"spacing": 10})
    except ValueError as exc:
        assert "spacing" in str(exc)
        return
    _boundary, nonmanifold, _collapsed = mesh_counts(shape)
    assert nonmanifold == 0, f"{nonmanifold} non-manifold edges"


def test_overlapping_spacing_is_not_exported():
    try:
        shape = load_shape("projects/led_stumps.py", {"spacing": 9})
    except ValueError as exc:
        assert "spacing" in str(exc)
        return
    solids = list(shape.solids())
    shared = solids[0] & solids[1]
    overlap = 0 if shared is None else shared.volume
    assert overlap == 0, f"neighbouring stumps overlap by {overlap} mm^3"
