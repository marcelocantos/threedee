# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""The shipped router-bit rack is a valid solid, clipped to z >= 0."""

import pytest

import router_bit_rack as rack

# Frozen pre-repair STEP volume at master 09a057d, also required by 🎯T45.
# Re-recording the current export baseline must not move this reference.
REFERENCE_VOLUME_MM3 = 107751.89554136177


def test_shipped_rack_is_a_valid_solid():
    solid = rack.build_rack()
    assert solid.is_valid
    assert len(solid.solids()) == 1
    box = solid.bounding_box()
    assert box.min.Z == pytest.approx(0, abs=1e-4)
    # STEP round-tripping changes the numerical volume slightly.
    assert solid.volume == pytest.approx(REFERENCE_VOLUME_MM3, rel=0, abs=0.1)
