# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""The ring cut must not meet the recess corners at zero width."""

from shape_exec import load_shape, mesh_counts


def test_ring_mesh_is_closed():
    shape = load_shape("projects/rotary_bearing.py")
    assert len(shape.solids()) == 1
    assert shape.is_valid
    boundary, nonmanifold, _collapsed = mesh_counts(shape)
    assert boundary == 0, f"{boundary} open edges"
    assert nonmanifold == 0, f"{nonmanifold} non-manifold edges"
