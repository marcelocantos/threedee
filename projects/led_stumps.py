# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""LED stumps — array of cylindrical spacers with center holes."""

from build123d import *

# Parameters
outer_d = 10
inner_d = 4.5
height = 20
spacing = 12

# Stumps are separate bodies. Spacing equal to the diameter makes them
# tangent, and the STL welds that contact into non-manifold edges.
# Anything tighter overlaps. The shipped spacing is 12 against a 10 mm stump.
if spacing <= outer_d:
    raise ValueError(
        f"spacing must exceed outer_d so neighbouring stumps do not touch "
        f"(spacing={spacing}, outer_d={outer_d})"
    )

# Single stump
stump = Cylinder(radius=outer_d / 2, height=height) - Cylinder(radius=inner_d / 2, height=height)

# Grid: 2 columns x 7 rows (matching original: i=0, j=0..1, k=0..6)
result = Compound(children=[
    Pos(j * spacing, k * spacing, 0) * stump
    for j in range(2)
    for k in range(7)
])

import export_part

export_part.export_stl(result, "led-stumps.stl")
export_part.export_step(result, "led-stumps.step")
export_part.preview(result)
