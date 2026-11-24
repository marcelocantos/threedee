# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""The snap tab must not meet the slot end on a tangent."""

import pytest

from shape_exec import load_shape, mesh_counts, self_intersect_faults


@pytest.mark.parametrize(
    "overrides",
    [
        None,
        {"dot": 1.5},
        {"dot": 2.5},
        {"hslotmid": 14.075},
        {"d": 0.0008},
    ],
)
def test_snap_tab_does_not_self_intersect_or_crack_the_mesh(overrides):
    shape = load_shape("projects/bosch_adapter.py", overrides)
    assert len(shape.solids()) == 1
    faults = self_intersect_faults(shape)
    assert faults == 0, f"{faults} self-intersection fault(s)"
    boundary, nonmanifold, _collapsed = mesh_counts(shape)
    assert boundary == 0, f"{boundary} open edges"
    assert nonmanifold == 0, f"{nonmanifold} non-manifold edges"
