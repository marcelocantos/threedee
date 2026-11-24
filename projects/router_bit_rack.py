# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Router bit rack — grid of tilted slots with reinforced beam structure."""

from math import floor

from build123d import *

# Slot parameters
slot_diam = 10
slot_height = 13
slot_tilt = 15  # degrees
slot_hole_diam = 6.625
hole_depth = 11
padding = 5

# Grid parameters
grid_unit_x = 24
grid_unit_y = 24.85
grid_cols = 9
grid_rows = 9
grid_width = grid_unit_x * grid_cols
grid_height = grid_unit_y * grid_rows

# Beam/rib parameters
beam_width = 4
rib_width = 1.5
strut_height = 7
rib_height = 1.5

# Mount parameters
mount_diam = 12
mount_inset = 1
mount_offset = beam_width / 2 + mount_diam / 2 - mount_inset

# OpenSCAD cube()/cylinder() default alignment (min-corner / axis-min).
BOX_ALIGN = (Align.MIN, Align.MIN, Align.MIN)
CYL_ALIGN = (Align.CENTER, Align.CENTER, Align.MIN)


def mount(i, j, a):
    """Corner/center mount with beveled hole."""
    y = i * grid_unit_y
    x = j * grid_unit_x
    bevel_diam = 9
    height = 3

    disc = Cylinder(radius=mount_diam / 2, height=height, align=CYL_ALIGN)
    bevel = Pos(0, 0, height - bevel_diam / 2) * Cone(
        bottom_radius=0, top_radius=bevel_diam / 2,
        height=bevel_diam / 2, align=CYL_ALIGN,
    )
    m = disc - bevel
    return Pos(x, y, 0) * Rot(0, 0, a) * Pos(mount_offset, mount_offset, 0) * m


mid_row = floor(grid_rows / 2)
mid_col = floor(grid_cols / 2)

solids = []

# Horizontal ribs and beams
for i in range(grid_rows + 1):
    y = i * grid_unit_y
    solids.append(Pos(0, y - rib_width / 2, 0) * Box(grid_width, rib_width, strut_height, align=BOX_ALIGN))
    solids.append(Pos(0, y - beam_width / 2, 0) * Box(grid_width, beam_width, rib_height, align=BOX_ALIGN))

# Vertical ribs and beams
for j in range(grid_cols + 1):
    x = j * grid_unit_x
    solids.append(Pos(x - rib_width / 2, 0, 0) * Box(rib_width, grid_height, strut_height, align=BOX_ALIGN))
    solids.append(Pos(x - beam_width / 2, 0, 0) * Box(beam_width, grid_height, rib_height, align=BOX_ALIGN))

# Tilted slot cylinders (outer)
for i in range(grid_rows + 1):
    for j in range(grid_cols + 1):
        cyl = Cylinder(radius=slot_diam / 2, height=slot_height + padding, align=CYL_ALIGN)
        solids.append(
            Pos(j * grid_unit_x, i * grid_unit_y, 0) * Rot(-slot_tilt, 0, 0) * Pos(0, 0, -padding) * cyl
        )

# Corner mounts
for args in [(0, 0, 0), (0, grid_cols, 90), (grid_rows, grid_cols, 180), (grid_rows, 0, 270)]:
    solids.append(mount(*args))
solids.append(mount(mid_row, mid_col, 0))

# Reinforced horizontal beam at row 4
solids.append(
    Pos(0, 4 * grid_unit_y - beam_width / 2, 0) * Box(grid_width, beam_width, strut_height, align=BOX_ALIGN)
)

# Reinforced vertical strut near center mount
x_strut = mid_col * grid_unit_x + mount_offset + mount_diam / 2 - 1.5
solids.append(Pos(x_strut, 0, 0) * Box(beam_width - rib_width, grid_height, strut_height, align=BOX_ALIGN))

union_all = solids[0].fuse(*solids[1:])

# --- Subtractions ---
# Hole cylinders
holes = []
for i in range(grid_rows + 1):
    for j in range(grid_cols + 1):
        cyl = Cylinder(radius=slot_hole_diam / 2, height=slot_height, align=CYL_ALIGN)
        holes.append(
            Pos(j * grid_unit_x, i * grid_unit_y, 0)
            * Rot(-slot_tilt, 0, 0)
            * Pos(0, 0, slot_height - hole_depth)
            * cyl
        )

# Clip below z=0. Subtracting a box whose top face lies on the beam
# bottoms builds one planar face whose wires OCCT rejects
# (BRepCheck_IntersectingWires) once two tilted slot cylinders meet the
# grid. A plane split keeps the same solid and a valid face.
holed = union_all - holes[0].fuse(*holes[1:])
result = split(holed, Plane.XY, keep=Keep.TOP)

import export_part

export_part.export_stl(result, "router-bit-rack.stl")
export_part.export_step(result, "router-bit-rack.step")
export_part.preview(result)
