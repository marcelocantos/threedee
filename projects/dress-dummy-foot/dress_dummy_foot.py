# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Dress-dummy foot: printable replacement for a black moulded foot.

A flat, roughly triangular foot, symmetrical top to bottom: a central
web with the same raised perimeter wall and Warren truss of ribs on each
face (the underside mirrors the top through the mid-plane). The tall end
(X = 0) carries a web-level flange outside the end wall with two posts,
a small walled slot and an edge notch. The long straight mounting edge
(Y = 0) has a tab at each end standing about 4.6 mm proud of it; the toe
tab has three small nubs. The toe (right) is the narrow end.

The outline and the top face were measured off the CrealityScan mesh
(`scan/dress-dummy-foot-scan.stl`, put in this frame by
`register_scan.py`). The scan only saw the top face; Marcelo confirmed
the part is symmetrical, so the underside is the top mirrored. Total
thickness and the rib depth are his calliper readings. The original is
bowed about 3.5-4 mm along its length; this model is flat.

Part frame: X along the mounting edge, Y towards the top edge, Z up from
the underside's wall tips (Z = 0) to the top face's wall tips.

Recommended print: split at the web mid-plane into two halves, each
printed cut face down with no supports, then pinned and glued. Ten
alignment pins (offcuts of 1.75 mm filament) press into the same size
hole in each half, so the halves locate themselves; the layout is
asymmetric, so they only go together one way.
Exports:

- `dress-dummy-foot.stl/.step`   solid 9.5 mm part, no pin holes or bosses (reference, or to print flat on supports)
- `dress-dummy-foot-plate.stl`   the same, turned diagonally and centred on a 256 mm plate
- `dress-dummy-foot-half-top.stl`, `-half-bottom.stl`   halves in print orientation (pin version)
- `dress-dummy-foot-pin-coupon-{top,bottom}.stl`   one pin's worth of each half, to test the fits first
- `dress-dummy-foot-half-*-plate.stl`   each half turned diagonally and centred on a 256 mm plate (one plate each)

`--one-piece` previews the solid part. Both the solid part and the
split/pin parts are exported either way.

    uv run --frozen --offline python projects/dress-dummy-foot/dress_dummy_foot.py --no-preview
"""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from build123d import *

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_part  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--no-preview", action="store_true", help="Export without opening the CAD viewer")
parser.add_argument("--one-piece", action="store_true", help="Preview the solid 9.5 mm part (no split, no pin holes or bosses). Both versions are always exported.")
parser.add_argument("--shorten", type=float, default=None, help="Cut this much off the toe end (mm, 0-40)")
parser.add_argument("--toe-trim", type=float, default=None, help="Chamfer this much off the toe's top corner (mm, 0-25)")
args = parser.parse_args()

# ---------------------------------------------------------------------------
# Settings (mm).
# ---------------------------------------------------------------------------
LINE = 0.42                 # DESIGN: extrusion width, 0.4 mm nozzle
LAYER = 0.20                # DESIGN: 0.20mm Standard @BBL X1C

# Heights: 9.5 mm total is Marcelo's corrected calliper reading after the
# v5 one-piece print came out too thick (the earlier 10.4 mm was wrong).
# The 4.2 mm plate is kept; the ribs and walls are trimmed equally on
# both faces. 2.65 mm and 9.5 mm are not whole 0.2 mm layers; the slicer
# rounds them.
total_thickness = 9.5         # MEASURED Marcelo, 3 Dec 2026, after the v5 print: 9.5 mm, not 10.4
wall_height = 2.65            # DESIGN: (9.5 - 4.2) / 2, trimmed equally both faces (was 3.1)
rib_height = 2.65             # DESIGN: same as wall_height
web = total_thickness - 2 * wall_height  # 4.2 kept; Marcelo: "the plate itself should be 4.2 mm"
rim_wall = 5 * LINE           # 2.1  MEASURED scan: top, slanted and toe walls, 2.0-2.2 across the top
edge_wall = 7 * LINE          # 2.94 MEASURED scan: mounting-edge wall, outer face to where the ribs land (3.0)
end_wall = 7 * LINE           # 2.94 MEASURED scan: wall between the pockets and the end flange (3.1)
rib_width = 4 * LINE          # 1.68 MEASURED scan: 0.9-1.6 flat on top; the sides are drafted and hidden from the scanner
nub_height = 1.8              # MEASURED scan: three nubs under the toe tab, about 2 mm wide

# Alignment pins: offcuts of 1.75 mm filament (round, straight, and accurate
# to +-0.02 mm, which printed pins lying flat or standing up are not, and
# printed pins on the cut face would need supports, since that face is on
# the bed). The v4 coupon (1.85 mm sockets / 2.00 mm locating holes) printed
# about 0.2 mm undersize on the X1C with a 0.4 mm nozzle and no X-Y hole
# compensation (Marcelo, 1-2 Dec 2026): the 1.85 mm sockets would not take
# filament at all, and the 2.00 mm holes took it only with forcing — the
# snug press fit he wanted. Both halves now use that 2.00 mm size.
pin_diameter = 1.75           # DRAWING: 1.75 mm filament (Bambu PLA, +-0.02)
socket_clearance = 0.25       # DESIGN: bottom-half holes, diametral. 2.00 nominal, prints ~1.80: snug press fit (coupon)
locate_clearance = 0.25       # DESIGN: top-half holes, diametral. Same 2.00 mm snug press fit as the bottom
# Blind holes from the cut face, leaving at least 4 layers of cap under
# each boss. Whole layers, so this shortens automatically if the half
# gets thinner.
min_cap = 4 * LAYER           # 0.8
hole_depth = math.floor((web / 2 + wall_height - min_cap) / LAYER) * LAYER
pin_end_gap = 0.6             # DESIGN: pin is this much shorter than both holes, so glue squeeze-out can't hold the halves apart
mouth_chamfer = 0.4           # DESIGN: 45-degree lead-in at each hole mouth; also stops elephant's foot closing the mouth
min_hole_wall = 0.8           # DESIGN: solid plastic around every hole
# 5 mm nominal; grows if a larger hole would leave less than min_hole_wall.
boss_diameter = max(5.0, pin_diameter + max(socket_clearance, locate_clearance) + 2 * min_hole_wall)
pin_inset = 2.6               # DESIGN: pin centre in from the outer face where a pin sits on a perimeter wall

shorten = 0.0 if args.shorten is None else args.shorten     # DESIGN: cut off the toe end if the bed is too small (0-40)
toe_trim = 0.0 if args.toe_trim is None else args.toe_trim  # DESIGN: chamfer off the toe's top corner first (0-25)

bed_size = 256.0            # Bambu X1 Carbon
bed_margin = 5.0            # DESIGN: keep-out round the bed edge for the fit check
pla = 1.24                  # g/cm^3

assert 0 <= shorten <= 40 and 0 <= toe_trim <= 25
assert web > 2 * LAYER and rib_height <= wall_height
assert hole_depth <= round(web / 2 + wall_height - min_cap, 6) and hole_depth >= 4 * LAYER
assert boss_diameter >= pin_diameter + max(socket_clearance, locate_clearance) + 4 * LINE

# ---------------------------------------------------------------------------
# Measured outline (MEASURED scan, part frame; arcs are sampled).
# ---------------------------------------------------------------------------


def arc3(p0, p1, p2, n=8):
    """Points on the circle through p0, p1, p2, from p0 to p2 (excluding p0)."""
    (ax, ay), (bx, by), (cx, cy) = p0, p1, p2
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax**2 + ay**2) * (by - cy) + (bx**2 + by**2) * (cy - ay) + (cx**2 + cy**2) * (ay - by)) / d
    uy = ((ax**2 + ay**2) * (cx - bx) + (bx**2 + by**2) * (ax - cx) + (cx**2 + cy**2) * (bx - ax)) / d
    a0, a1, a2 = (math.atan2(p[1] - uy, p[0] - ux) for p in (p0, p1, p2))
    rad = math.hypot(ax - ux, ay - uy)

    def norm(a):
        return a % (2 * math.pi)

    ccw = norm(a1 - a0) < norm(a2 - a0)
    sweep = norm(a2 - a0) if ccw else -norm(a0 - a2)
    return [(ux + rad * math.cos(a0 + sweep * i / n), uy + rad * math.sin(a0 + sweep * i / n)) for i in range(1, n + 1)]


# Outer faces of the two top edges, as lines.
def top_y(x):           # MEASURED scan: straight top edge, -7.64 deg to the mounting edge
    return 50.51 - 0.1341 * (x - 92.76)


def slant_y(x):         # MEASURED scan: slanted top edge, -25.2 deg
    return 85.23 - 0.4709 * (x - 15.72)


corner_x = 88.16        # where the two top edges meet
pts = [
    (0.0, 0.0),
    (17.0, 0.0),
    *arc3((17.0, 0.0), (20.3, 3.3), (24.0, 4.6)),   # end tab runs out into the mounting edge
    (227.1, 4.6),
    (231.7, 3.6),
    (236.0, 0.0),                                    # toe tab
    (259.9, 0.0),
    *arc3((259.9, 0.0), (265.4, 2.2), (267.4, 7.0)),
    (267.4, 21.2),
    *arc3((267.4, 21.2), (266.6, 24.6), (262.3, top_y(262.3))),
    (corner_x, top_y(corner_x)),
    (10.9, slant_y(10.9)),
    (10.1, 90.4),
    (0.7, 90.1),
    (0.0, 88.6),
    (0.0, 24.2),
    (0.5, 21.8),                                     # notch in the end edge
    (4.1, 21.4),
    (4.1, 18.4),
    (1.5, 18.0),
    (0.0, 15.4),
]

# Rib centre lines (MEASURED scan, fitted to the rib tops).
ribs = [
    ((14.22, 82.40), (67.96, 9.64)),
    ((18.00, 8.67), (89.89, 47.88)),
    ((90.08, 49.04), (121.03, 7.63)),
    ((120.98, 7.63), (162.11, 38.45)),
    ((162.18, 38.74), (185.64, 7.70)),
    ((185.34, 7.88), (225.52, 29.56)),
    ((226.01, 30.41), (260.56, 7.69)),
]

# End wall centre line, leaning 2.5 deg off square (MEASURED scan).
end_wall_line = ((15.25, 2.6), (11.70, 82.6))


def end_wall_x(y):
    (x0, y0), (x1, y1) = end_wall_line
    return x0 + (y - y0) * (x1 - x0) / (y1 - y0)


# End features: (x0, x1, y0, y1) rectangles, raised to full height (MEASURED scan).
EW = "end-wall"
end_blocks = [
    (0.0, 4.1, 0.0, 18.4),     # bottom post
    (6.9, 10.1, 0.0, 18.2),    # outer bar of the slot frame
    (6.9, EW, 15.6, 18.2),     # top of the slot frame
    (10.1, EW, 0.0, 5.6),      # bottom of the slot frame (slot is 10.1-wall by 5.6-15.6)
    (0.7, 4.9, 71.6, 90.4),    # top post
    (8.3, EW, 71.6, 90.4),     # end wall thickens at the top
]
nub_x = [238.8, 249.0, 258.5]  # MEASURED scan: nub centres under the toe tab
nub_width = 2.0


# Alignment pins (DESIGN). Ten, spread over the full length and both long
# edges: the two end posts, three on the mounting-edge wall at truss
# nodes, the toe tab, and four along the top and slanted walls. Each sits
# on a wall (with a boss) on both faces, so its hole stays inside solid
# plastic. No two positions swap under a turn or a flip of the outline,
# so the halves only go together one way.


def on_top_wall(x):
    """Pin centre pin_inset in from the straight top edge's outer face, at x."""
    a = math.atan(0.1341)
    return (x - pin_inset * math.sin(a), top_y(x) - pin_inset * math.cos(a))


def on_slant_wall(x):
    """Pin centre pin_inset in from the slanted top edge's outer face, at x."""
    a = math.atan(0.4709)
    return (x - pin_inset * math.sin(a), slant_y(x) - pin_inset * math.cos(a))


pins = {
    "tall end, bottom post": (2.1, 9.0),
    "tall end, top post": (2.8, 81.0),
    "slanted wall": on_slant_wall(54.6),
    "top corner": on_top_wall(92.0),               # just past the slanted/straight corner
    "mounting edge 1": (68.0, 4.6 + pin_inset),    # top rib A lands here
    "mounting edge 2": (121.0, 4.6 + pin_inset),   # ribs C/D node
    "top wall": on_top_wall(162.1),                # ribs D/E node
    "mounting edge 3": (185.5, 4.6 + pin_inset),   # ribs E/F node
    "top wall, toe": on_top_wall(225.8),           # ribs F/G node
    "toe tab": (248.0, 0.0 + pin_inset),
}
pin_xy = list(pins.values())
pin_length = 2 * hole_depth - pin_end_gap
coupon_box = (108.0, 134.0, -3.0, 20.0)  # DESIGN: X0, X1, Y0, Y1 round the "mounting edge 2" pin

# ---------------------------------------------------------------------------
# Geometry.
# ---------------------------------------------------------------------------


def poly(points):
    return make_face(Polyline(*points, close=True))


def rect(x0, x1, y0, y1):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def strip(p, q, width, extend=0.0):
    p, q = np.array(p, float), np.array(q, float)
    t = (q - p) / np.linalg.norm(q - p)
    n = np.array([-t[1], t[0]]) * width / 2
    p, q = p - t * extend, q + t * extend
    return poly([tuple(p - n), tuple(q - n), tuple(q + n), tuple(p + n)])


def union(faces):
    out = faces[0]
    for f in faces[1:]:
        out = out + f
    return out


length = 267.4
outline = poly(pts)
for x in nub_x:
    outline = outline + rect(x - nub_width / 2, x + nub_width / 2, -nub_height, 0.5)
if toe_trim > 0:
    # Chamfer the toe's top corner: 1.6 x toe_trim along the top edge, toe_trim down the toe end.
    x_end = length - shorten
    ax = x_end - 1.6 * toe_trim
    ay, by = top_y(ax), top_y(x_end) - toe_trim
    outline = outline - poly([(ax, ay), (ax, ay + 30), (x_end + 30, ay + 30), (x_end + 30, by), (x_end, by)])
if shorten > 0:
    outline = outline & rect(-5, length - shorten, -10, 100)

# Walls: the same plan on both faces. Everything right of the end wall's
# centre line gets the rim; the end flange does not.
right = poly([(end_wall_x(-10), -10), (400, -10), (400, 110), (end_wall_x(110), 110)])
rim = (outline - offset(outline, -rim_wall, kind=Kind.INTERSECTION)) & right
edge = (outline - offset(outline, -edge_wall, kind=Kind.INTERSECTION)) & right & rect(-5, 400, -10, 12)
walls = [rim, edge, strip((end_wall_x(-5), -5), (end_wall_x(95), 95), end_wall)]
for x0, x1, y0, y1 in end_blocks:
    x1 = end_wall_x((y0 + y1) / 2) if x1 == EW else x1
    walls.append(rect(x0, x1, y0, y1))
for x in nub_x:
    walls.append(rect(x - nub_width / 2, x + nub_width / 2, -nub_height, 2.0))
walls_plain = union(walls) & outline
bosses = union([Pos(x, y) * Circle(boss_diameter / 2) for x, y in pin_xy]) & outline
walls = (walls_plain + bosses) & outline

rib_face = union([strip(p, q, rib_width, extend=3.0) for p, q in ribs]) & outline

web_lo = wall_height
web_hi = wall_height + web
mid = (web_lo + web_hi) / 2

# One face (web top upwards); the underside is its mirror through the mid-plane.
# foot_plain is the solid part (no pin holes, no bosses).
# foot adds the pin bosses and is what the split halves are cut from.
def _body(wall_face):
    top = Pos(0, 0, web_hi) * extrude(wall_face, wall_height) + Pos(0, 0, web_hi) * extrude(rib_face, rib_height)
    return Pos(0, 0, web_lo) * extrude(outline, web) + top + top.mirror(Plane.XY.offset(mid))


foot_plain = _body(walls_plain)
foot = _body(walls)

# Halves, split at the web mid-plane, with the same snug press-fit blind
# holes from the cut face in both halves.


def pin_holes(diameter, down):
    """Blind holes from the cut plane, with a 45-degree mouth chamfer."""
    r = diameter / 2
    out = []
    for x, y in pin_xy:
        bore = Pos(x, y, mid - hole_depth if down else mid) * Cylinder(r, hole_depth, align=(Align.CENTER, Align.CENTER, Align.MIN))
        if down:
            lead = Pos(x, y, mid - mouth_chamfer) * Cone(r, r + mouth_chamfer, mouth_chamfer, align=(Align.CENTER, Align.CENTER, Align.MIN))
        else:
            lead = Pos(x, y, mid) * Cone(r + mouth_chamfer, r, mouth_chamfer, align=(Align.CENTER, Align.CENTER, Align.MIN))
        out += [bore, lead]
    return union(out)


cutter_hi = Pos(0, 0, mid) * extrude(rect(-20, 300, -20, 120), total_thickness)
half_top = (foot & cutter_hi) - pin_holes(pin_diameter + locate_clearance, down=False)
half_bottom = (foot - cutter_hi) - pin_holes(pin_diameter + socket_clearance, down=True)
pin_solids = union([Pos(x, y, mid - hole_depth + pin_end_gap / 2) * Cylinder(pin_diameter / 2, pin_length, align=(Align.CENTER, Align.CENTER, Align.MIN)) for x, y in pin_xy])
# Print orientation: cut face down. Top half drops; bottom half turns over about X.
half_top_print = Pos(0, 0, -mid) * half_top
half_bottom_print = Pos(0, 0, mid) * half_bottom.rotate(Axis.X, 180)
half_bottom_print = Pos(0, -half_bottom_print.bounding_box().min.Y, 0) * half_bottom_print

# At least min_hole_wall of solid around every hole, in the web and in
# the bosses/walls the pins sit on. The 0.8 mm cap above each hole is
# the hole_depth assert above.
def _covers(face, x, y, r):
    rest = (Pos(x, y) * Circle(r)) - face
    return (0.0 if rest is None else rest.area) < 1e-4


_probe_r = pin_diameter / 2 + max(socket_clearance, locate_clearance) / 2 + min_hole_wall
for _name, (_x, _y) in pins.items():
    if not _covers(outline, _x, _y, _probe_r):
        raise AssertionError(f"{_name}: less than {min_hole_wall} mm wall in the web")
    if not _covers(walls, _x, _y, _probe_r):
        raise AssertionError(f"{_name}: less than {min_hole_wall} mm wall in the bosses/walls")

# ---------------------------------------------------------------------------
# Bed fit.
# ---------------------------------------------------------------------------
usable = bed_size - 2 * bed_margin
outline_xy = np.array([(v.X, v.Y) for v in outline.vertices()])


def rot2(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, s], [-s, c]])


best = min((max(np.ptp(outline_xy @ rot2(d), axis=0)), d) for d in np.arange(0.0, 180.0, 0.25))
fits_one = best[0] <= usable

# Two halves on one plate: each needs the bed's diagonal, so they cannot
# share a plate (checked by raster nesting, 30 Nov 2026). One plate each.

def place(shape, deg, centre_xy):
    s = shape.rotate(Axis.Z, deg)
    b = s.bounding_box()
    return Pos(centre_xy[0] - b.center().X, centre_xy[1] - b.center().Y, -b.min.Z) * s


bb = foot.bounding_box()
export_part.require_span(bb.size.Z, bb.size.X, total_thickness, length, what="foot")
report = {
    "length_mm": round(bb.size.X, 1),
    "width_mm": round(bb.size.Y, 1),
    "thickness_mm": round(bb.size.Z, 2),
    "web_mm": round(web, 2),
    "web_z_mm": [round(web_lo, 2), round(web_hi, 2)],
    "wall_height_mm": round(wall_height, 2),
    "rib_height_mm": round(rib_height, 2),
    "mid_z_mm": round(mid, 2),
    "hole_depth_mm": round(hole_depth, 2),
    "single_part_diagonal_angle_deg": float(best[1]),
    "single_part_square_mm": round(float(best[0]), 1),
    "usable_square_mm": usable,
    "fits_diagonal": bool(fits_one),
    "plates": 2,
    "mass_g": round(foot.volume / 1000 * pla, 1),
    "half_top_mass_g": round(half_top.volume / 1000 * pla, 1),
    "half_bottom_mass_g": round(half_bottom.volume / 1000 * pla, 1),
    "pins": len(pin_xy),
    "pin": "1.75 mm filament offcuts",
    "pin_length_mm": round(pin_length, 2),
    "socket_hole_mm": {"half": "bottom", "diameter": round(pin_diameter + socket_clearance, 2), "clearance": socket_clearance, "depth": round(hole_depth, 2)},
    "locate_hole_mm": {"half": "top", "diameter": round(pin_diameter + locate_clearance, 2), "clearance": locate_clearance, "depth": round(hole_depth, 2)},
    "mouth_chamfer_mm": mouth_chamfer,
    "pin_positions": {k: [round(v[0], 1), round(v[1], 1)] for k, v in pins.items()},
    "shorten_mm": shorten,
    "toe_trim_mm": toe_trim,
    "boss_diameter_mm": round(boss_diameter, 2),
    "min_hole_wall_mm": min_hole_wall,
    "one_piece_mass_g": round(foot_plain.volume / 1000 * pla, 1),
}
print(json.dumps(report, indent=2))

out = Path(__file__).resolve().parent / "export"
out.mkdir(exist_ok=True)
for stale in ["dress-dummy-foot-bed.stl"]:
    (out / stale).unlink(missing_ok=True)
stl = dict(tolerance=0.02, angular_tolerance=0.1)
export_part.export_stl(foot_plain, str(out / "dress-dummy-foot.stl"), **stl)
export_part.export_step(foot_plain, str(out / "dress-dummy-foot.step"))
export_part.export_stl(place(foot_plain, best[1], (bed_size / 2, bed_size / 2)), str(out / "dress-dummy-foot-plate.stl"), **stl)
export_part.export_stl(half_top_print, str(out / "dress-dummy-foot-half-top.stl"), **stl)
export_part.export_stl(half_bottom_print, str(out / "dress-dummy-foot-half-bottom.stl"), **stl)
export_part.export_stl(pin_solids, str(out / "dress-dummy-foot-pins-assembled.stl"), **stl)
coupon = Pos(0, 0, -20) * extrude(rect(*coupon_box), 60)
export_part.export_stl(Pos(0, 0, -mid) * (half_top & coupon), str(out / "dress-dummy-foot-pin-coupon-top.stl"), **stl)
export_part.export_stl(Pos(0, 0, mid) * (half_bottom & coupon).rotate(Axis.X, 180), str(out / "dress-dummy-foot-pin-coupon-bottom.stl"), **stl)
export_part.export_stl(half_top, str(out / "dress-dummy-foot-half-top-assembled.stl"), **stl)
export_part.export_stl(half_bottom, str(out / "dress-dummy-foot-half-bottom-assembled.stl"), **stl)
# The bottom half is turned over about X, so its footprint is mirrored: turn it the other way.
for name, shape, deg in [("half-top", half_top_print, best[1]), ("half-bottom", half_bottom_print, -best[1])]:
    export_part.export_stl(place(shape, deg, (bed_size / 2, bed_size / 2)), str(out / f"dress-dummy-foot-{name}-plate.stl"), **stl)
(out / "fit.json").write_text(json.dumps(report, indent=2) + "\n")

if not args.no_preview:
    export_part.preview(foot_plain if args.one_piece else foot)
