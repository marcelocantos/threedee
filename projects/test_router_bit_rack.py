# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""The rack must be one valid solid. The untilted rack already is."""

import pytest

from shape_exec import load_shape


@pytest.mark.parametrize(
    "overrides",
    [
        None,
        {"padding": 4},
        {"slot_tilt": 0},
    ],
)
def test_rack_is_one_valid_solid(overrides):
    shape = load_shape("projects/router_bit_rack.py", overrides)
    assert len(shape.solids()) == 1
    assert shape.is_valid
