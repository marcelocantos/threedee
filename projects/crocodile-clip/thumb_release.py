# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Thumb-release tooth and through-hole for the Crazy Crocodile Clip.

The official print-in-place clip is a scissors hinge about Z. The true
pin centre is (125.29273, 130.52351). Jaw B (the headed top snout) stays
in the open print pose; a rigid +180° rotation of B about that pin
(right-hand, +Z) closes it onto jaw A (the longer hooked bottom snout)
with the teeth interleaved and A's hook engaged on B's end lobe. The
hole is modelled in that latched pose and rotated by -180° back onto
print-pose A. The tooth is an arc segment centred on the same hinge,
hanging from the underside of B's big distal end lobe (the rounded tip
of the top snout, not the last rib one station back), through a new
hole in A, and 4.5 mm past A's outer face when latched.

v3.8 keeps the v3.7 front-face ramp on jaw B and everything else,
and reduces the v3.7 flush flank growth so the hole in A no longer
breaks out of A's top and bottom faces. The flank curves still
keep their shape and are only translated, by FLANK_GROWTH = 0.83 mm
each side. That is the largest growth that leaves a printable
minimum skin of two slicer perimeters (HOLE_SKIN_MIN = 0.87 mm:
outer_wall_line_width 0.42 + inner_wall_line_width 0.45 from the
X1C 0.4 mm / 0.16 mm High Quality slice) at the worst point,
while keeping the 0.30 mm root clearance that v3.6 already
printed and latched with (v3.6 clamped the hole to a 1.7 mm
floor, which tightened clearance at the root from 0.50 to 0.30).
The worst point is the root of the hole (theta <= THETA_FACE),
where A's wall already exists at full height on the hinge-ward
side (r ~ 80.2-81.5, theta ~ 1.25-3.23), not A's nominal inner
face at r = 84, theta = 3.442. The root is now z = 1.17 .. 10.83
and the tip grows from 4.22 to 5.88 mm (z = 3.06 .. 8.94). The
conforming hole (+0.5 mm per side) is clamped to HOLE_SKIN_MIN
so it cannot break out; the clamp binds only at the root.

v3.8 keeps the v3.7 reshape of the front (distal end) face of jaw B, which the
hook lip has to ride over to unlatch: a Z-extruded ramp, fitted to
Marcelo's stroke 01M8DAN58K983XP2Z80S9P9K0H and smoothed to a cubic
Hermite in (theta, r), leaves B's end tangentially at theta
FRONT_RAMP_TH_S and lands tangent and flush on the tooth's
catch-facing face (r = R_OUTER) at FRONT_RAMP_TH_T. It is a negative
part on B, so the official jaw mesh stays byte-identical. The
snap-off leaf moves to LEAF_THETA, on the uncut apex, so the ramp
does not sever its neck. NOSE_RADIUS 3.72, CLEARANCE 0.5, radial
extents and no-brim slice are unchanged from v3.6.

Pushing the tab in the hinge-open direction levers the top jaw out of
the snap catch. Because the tooth and the hole share the hinge axis,
the tooth slides along its own path as the jaws open. The official
flat pose is unchanged.

Bodies stay separate: the tooth is a normal part unioned only with B in
the print pose; the leaf is a normal part fused to B's tip on the bed;
the hole is a negative part that only meets A. The official jaw mesh
(object_12) is copied byte-identical.

Run from the repo root:

    uv run --frozen --offline python projects/crocodile-clip/thumb_release.py --no-preview

Or: make projects/crocodile-clip/export/.stamp
"""

from __future__ import annotations

import argparse
import math
import sys
import zipfile
from pathlib import Path
from zipfile import ZIP_DEFLATED

from build123d import (
    Axis,
    BuildPart,
    BuildSketch,
    BuildLine,
    Circle,
    Line,
    Locations,
    Mode,
    Plane,
    ThreePointArc,
    make_face,
    Rectangle,
    RectangleRounded,
    Vector,
    extrude,
    fillet,
    loft,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_part  # noqa: E402

HERE = Path(__file__).resolve().parent
EXPORT = HERE / "export"
OFFICIAL_3MF = EXPORT / "CrazyCrocodileClip_X2D.3mf"

# --- Measured from the official printed jaws, after component + build transforms ---
# True pin centre, fitted independently on A and B (rms = 0). An earlier
# "refined" point at (125.631, 133.982) sat ~3.47 mm off the pin and made
# rigid rotation look tip-to-tip; do not use it.
HINGE_XY = (125.29273, 130.52351)
# Unit radial through the centroid of B's distal end lobe, and unit across
# (B's serrated side is +N_B, a +90° CCW rotation of V_B about +Z).
V_B = (-0.74122041, 0.67126173)
N_B = (-0.67126173, -0.74122041)
# The tooth hangs from the underside of B's big distal end lobe — the
# large rounded tip of the top snout — not the last rib. Filled-plan
# width of that lobe peaks at 8.54 mm at r = 84.25 mm. Outer radius is
# held at 85.50 mm so the shank stays clear of the hook wrap (r ≳ 86.25).
# B's tip is at r = 87.4815 mm.
LOBE_ALONG = 84.0
LOBE_BACK_AC = -3.585
LOBE_UNDERSIDE_AC = 4.941
LOBE_WIDTH = 8.526
B_TIP_R = 87.4815
R_MID = LOBE_ALONG
# Latched pose: B rotated +180° CCW about the true pin (right-hand, +Z),
# or equivalently the hole built in B's print frame and swung by -180°
# onto print-pose A. Polar angles are from V_B toward N_B. At r = 84.0 mm,
# closed A is a single 4.30 mm wall at theta 3.442 .. 6.386 deg (the
# hook-mouth floor, just proximal of the hook wrap). At the fatter inner
# radius the same wall starts earlier and runs slightly longer, so the
# hole thetas below are the envelope over r = 80.20–85.80 mm.
CLOSE_ANGLE_DEG = 180.0
A_INNER_THETA = 3.442  # at r = 84.0, for reference
A_OUTER_THETA = 6.386
A_INNER_AC = 5.040
A_OUTER_AC = 9.337

# --- Design parameters (v3.8) ---
# Root cross-section: 5 mm radial × 8 mm in Z at B's lobe face.
# Outer radius is unchanged from v2 (85.50) so the tooth stays clear
# of the hook; inner radius is reduced by 2 mm (80.50) so the thumb
# pad is fatter toward the hinge.
TOOTH_RADIAL = 5.0
# Jaw B's side faces at the lobe, measured from the official mesh
# (flat from z = 0 to 12, with ~0.5 mm edge rounds).
JAW_Z_MIN = 0.00
JAW_Z_MAX = 12.00
# v3.6 flank endpoints (the v3.2 curve affine-scaled onto root
# z = 2.00 .. 10.00, tip 3.89 .. 8.11). The curve is kept and
# each flank is translated outward by FLANK_GROWTH.
Z_BOT_ROOT_V36 = 2.00
Z_TOP_ROOT_V36 = 10.00
Z_BOT_TIP_V36 = 3.89
Z_TOP_TIP_V36 = 8.11
PROFILE_Z_MAX = 3.89  # top of the unscaled v3.2 underside knots
# Two perimeters in the X1C slice: outer 0.42 + inner 0.45.
# v3.6 already printed and latched with 0.30 mm clearance at the
# root (its 1.7 mm skin floor tightened the 0.50 mm design
# clearance there). Largest growth that keeps both:
#   FLANK_GROWTH = Z_BOT_ROOT_V36 - HOLE_SKIN_MIN - ROOT_CLEARANCE_MIN
HOLE_SKIN_MIN = 0.87
ROOT_CLEARANCE_MIN = 0.30
FLANK_GROWTH = Z_BOT_ROOT_V36 - HOLE_SKIN_MIN - ROOT_CLEARANCE_MIN  # 0.83
Z_BOT_ROOT = Z_BOT_ROOT_V36 - FLANK_GROWTH  # 1.17
Z_TOP_ROOT = Z_TOP_ROOT_V36 + FLANK_GROWTH  # 10.83
Z_BOT_TIP = Z_BOT_TIP_V36 - FLANK_GROWTH  # 3.06
Z_TOP_TIP = Z_TOP_TIP_V36 + FLANK_GROWTH  # 8.94
TOOTH_Z = Z_TOP_ROOT - Z_BOT_ROOT  # 9.66 at B's lobe face
# Plan extent of the tooth's bounding box along Y. A 1 mm window in
# require_span is the tripwire; the literal is the one in
# tools/test_solid_span.py, not a value recomputed from the solid there.
THUMB_PLAN_LENGTH_MM = 15.078
TIP_Z = Z_TOP_TIP - Z_BOT_TIP  # 5.88
Z_CENTER = 6.0
Z_HEIGHT = 12.0
# B's lobe +theta face, where the red outline meets the jaw's top
# and the bed (stroke starts at 3.178–3.231°; geometric underside
# at ac = 4.941, r = 84 is 3.366°). The curve starts here and is
# stretched in s-space from the v2 tip (8.091°) onto the 4.5 mm
# v3 tip (9.455°).
THETA_FACE = 3.230
# Monotone PCHIP knots of the unscaled v3.2 underside, z_bot(s) in
# [0, 3.89], s in [0, 1] along [THETA_FACE, THETA_TIP]. _z_range
# affine-scales this onto [Z_BOT_ROOT, Z_BOT_TIP] so the curve
# shape is kept; z_top = 12 - z_bot.
PROFILE_S = (
    0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45,
    0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95,
    1.00,
)
PROFILE_Z_BOT = (
    0.0000, 0.7634, 1.2206, 1.5741, 1.8607, 2.1335, 2.4070, 2.6785,
    2.9214, 3.1145, 3.2600, 3.3349, 3.4579, 3.5912, 3.6401, 3.7350,
    3.8378, 3.8609, 3.8900, 3.8900, 3.8900,
)
# Safety floor for the hole in A. Sized to two slicer perimeters
# (0.87 mm). With FLANK_GROWTH = 0.83 the unclamped hole would
# leave only 0.67 mm at the root, so the floor binds there and
# leaves ROOT_CLEARANCE_MIN = 0.30 mm (the v3.6 precedent). It
# does not bind at A's inner face (unclamped skin 0.94 mm) or
# further out, so the 0.50 mm design clearance is kept there.
# The hole no longer breaks out of A; this overrun is unused by the
# hole. The front-ramp cutter still uses FRONT_CUTTER_OVERRUN so it
# cleanly through-cuts B's full 12 mm height.
HOLE_Z_OVERRUN = 0.0
FRONT_CUTTER_OVERRUN = 0.5
# Root: start inside the lobe (back is -3.585 at mid-radius), leave a
# 2.0 mm back wall of arc. No separate wider pad: the 5 mm shank is
# already fatter than v2's 4.5 mm pad on the inward side, and a pad
# past r = 85.50 would approach the hook wrap.
ROOT_AC_START = -1.585
TIP_PROTRUSION = 4.5  # arc length past A's outer face at r = 84, when latched
CLEARANCE = 0.5  # mm per side, all round the arc cross-section (from v3.4)
EDGE_FILLET = 0.4
TIP_FILLET = 1.0  # rounding of leftover free-end edges (not the plan nose)
# Plan-view (Z-extruded) quarter-circle on the corner between the free
# end (THETA_TIP face) and the catch-facing outer side (r = 85.50).
# 3.72 mm is measured from Marcelo's orange quarter-circle (ellipse
# 01M8BA8QTSGMDA89X6B10SYH89), projected through the v3.5 underside
# camera onto the tip plane z = 3.89 and fitted in print-frame XY
# (rms 0.001 mm). A fillet of this radius is constructed tangent to
# both faces, leaving 1.28 mm of flat on the hinge side of the tip.
# 4.2 mm would also fit (0.80 mm flat) but is larger than the drawing.
NOSE_RADIUS = 3.72
HOLE_FACE_OVERSHOOT = 1.0  # mm of arc past A's inner/outer faces
# Envelope of (A face ± 1 mm overshoot) over the hole's radial band
# r = 80.20–85.80, sampled on the uncut printed jaw A at the 180° latch.
THETA_HOLE_START = 0.50
THETA_HOLE_END = 7.30
# Snap-off leaf at B's distal tip, on the bed. 0.36 mm is the first
# 0.20 mm layer plus one 0.16 mm layer; the 1.6 mm neck is four 0.4 mm
# nozzle widths so it breaks cleanly; the 8 mm ear is ~50 mm² of
# first-layer area at the snout end that previously needed a brim.
LEAF_THICKNESS = 0.36
LEAF_EAR_DIAMETER = 8.0
LEAF_NECK_WIDTH = 1.6
LEAF_NECK_INSET = 1.5  # mm into B along V_B
LEAF_NECK_OUTSET = 1.0  # mm past B's tip along the leaf axis
# v3.7: the leaf axis is rotated from V_B (theta 0) to the uncut
# apex of B's end, so the front ramp does not cut through its neck.
LEAF_THETA = -1.75
# Front (distal end) ramp on jaw B, in (theta deg, r mm) about the
# hinge. Fitted to Marcelo's stroke 01M8DAN58K983XP2Z80S9P9K0H
# (rms 0.10 mm): a cubic Hermite from B's end outline at
# FRONT_RAMP_TH_S (r and slope matched) to r = R_OUTER, slope 0, at
# FRONT_RAMP_TH_T, then flush with the tooth's catch-facing face to
# FRONT_RAMP_TH_END (past B's +theta face). Z-extruded, all heights.
FRONT_RAMP_TH_S = -1.061
FRONT_RAMP_R_S = 87.249
FRONT_RAMP_SLOPE_S = 0.0484  # mm per degree, B's outline at TH_S
FRONT_RAMP_TH_T = 2.943
FRONT_RAMP_TH_END = 3.90
FRONT_RAMP_R_OUT = 88.00  # outside B's tip (87.48), inside the leaf ear
FRONT_RAMP_FLUSH_EPS = 0.01  # keeps the cutter off the tooth's face
LOFT_SECTIONS = 41  # denser samples through the steep root flare

# Derived polar extents (degrees from V_B toward N_B).
R_INNER = 80.50
R_OUTER = 85.50
THETA_ROOT = math.degrees(math.atan2(ROOT_AC_START, R_MID))
THETA_TIP = A_OUTER_THETA + math.degrees(TIP_PROTRUSION / R_MID)

# Build-item translation on the official plate (identity rotation).
BUILD_TRANSLATION = (128.102181, 130.98213, 6.0)


def _hinge_axis():
    return Axis((HINGE_XY[0], HINGE_XY[1], 0), (0, 0, 1))


def _radial_z_plane():
    """Vertical plane through the hinge at theta=0: X is +V_B, Y is world Z."""
    return _radial_z_plane_at(0.0)


def _radial_z_plane_at(theta_deg: float) -> Plane:
    """Vertical plane through the hinge at a polar angle from V_B toward N_B.

    X is radial at that angle, Y is world Z. The plane normal is chosen so
    a positive revolve about the hinge still sweeps toward B's serrated side.
    """
    th = math.radians(theta_deg)
    c, s = math.cos(th), math.sin(th)
    vr = (V_B[0] * c + N_B[0] * s, V_B[1] * c + N_B[1] * s)
    vt = (-V_B[0] * s + N_B[0] * c, -V_B[1] * s + N_B[1] * c)
    return Plane(
        origin=(HINGE_XY[0], HINGE_XY[1], 0),
        x_dir=Vector(vr[0], vr[1], 0),
        z_dir=Vector(-vt[0], -vt[1], 0),
    )


def _pchip(s: float, xs: tuple[float, ...], ys: tuple[float, ...]) -> float:
    """Monotone cubic Hermite (PCHIP-style) through xs, ys; s in the same unit."""
    if s <= xs[0]:
        return ys[0]
    if s >= xs[-1]:
        return ys[-1]
    # Fritsch–Carlson slopes.
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0] = d[0]
    m[-1] = d[-1]
    for i in range(1, n - 1):
        if d[i - 1] == 0.0 or d[i] == 0.0 or d[i - 1] * d[i] < 0.0:
            m[i] = 0.0
        else:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = 0
    while i < n - 2 and s > xs[i + 1]:
        i += 1
    t = (s - xs[i]) / h[i]
    t2 = t * t
    t3 = t2 * t
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


def _z_bot_of_s(s: float) -> float:
    s = 0.0 if s < 0.0 else 1.0 if s > 1.0 else s
    return _pchip(s, PROFILE_S, PROFILE_Z_BOT)


def _z_range(theta: float) -> tuple[float, float]:
    """Bottom and top Z of the tooth at a hinge angle (degrees from V_B).

    Root height z = Z_BOT_ROOT..Z_TOP_ROOT from the buried root until
    THETA_FACE, then the v3.6 concave flare translated outward by
    FLANK_GROWTH, flattening at the TIP_Z tip.
    """
    if theta <= THETA_FACE:
        return Z_BOT_ROOT, Z_TOP_ROOT
    s = (theta - THETA_FACE) / (THETA_TIP - THETA_FACE)
    # Affine-scale the v3.2 underside (0..Z_BOT_TIP) onto
    # (Z_BOT_ROOT..Z_BOT_TIP), preserving the concave shape.
    z32 = _z_bot_of_s(s)
    z36 = Z_BOT_ROOT_V36 + z32 / PROFILE_Z_MAX * (Z_BOT_TIP_V36 - Z_BOT_ROOT_V36)
    z_bot = z36 - FLANK_GROWTH
    return z_bot, Z_HEIGHT - z_bot


def _z_range_hole(theta: float) -> tuple[float, float]:
    """Hole Z range: tooth plus CLEARANCE, clamped to leave HOLE_SKIN_MIN.

    Does not silently cut A to the full flare height. The floor binds
    only at the root, where it leaves ROOT_CLEARANCE_MIN.
    """
    z0, z1 = _z_range(theta)
    z0c = z0 - CLEARANCE
    z1c = z1 + CLEARANCE
    if z0c < HOLE_SKIN_MIN:
        z0c = HOLE_SKIN_MIN
    if z1c > Z_HEIGHT - HOLE_SKIN_MIN:
        z1c = Z_HEIGHT - HOLE_SKIN_MIN
    return z0c, z1c


def _z_height(theta: float) -> float:
    """Tooth height in Z at a hinge angle (for measurements and hole depth)."""
    z0, z1 = _z_range(theta)
    return z1 - z0


def _nose_params(r_outer: float, radius: float) -> tuple[float, float, float]:
    """Fillet radius, centre radius, and centre theta for the plan nose.

    The fillet is tangent to the outer cylinder at r_outer and to the
    radial tip plane at THETA_TIP. The centre sits at (r_outer - radius,
    THETA_TIP - asin(radius / (r_outer - radius))).
    """
    R = radius
    r_c = r_outer - R
    dth = math.degrees(math.asin(R / r_c))
    th_c = THETA_TIP - dth
    return R, r_c, th_c


def _r_outer_at(
    theta: float,
    r_outer: float,
    radius: float,
    centre_r_outer: float | None = None,
    centre_radius: float | None = None,
) -> float:
    """Outer radius of a section, cut back by the Z-extruded plan nose.

    The hole uses the tooth's centre (centre_r_outer, centre_radius) with
    a concentric radius of NOSE_RADIUS + CLEARANCE, so the offset is exact.
    """
    if radius <= 0:
        return r_outer
    ref_r = r_outer if centre_r_outer is None else centre_r_outer
    ref_R = radius if centre_radius is None else centre_radius
    _, r_c, th_c = _nose_params(ref_r, ref_R)
    if theta <= th_c + 1e-9:
        return r_outer
    dth = math.radians(theta - th_c)
    b = -2.0 * r_c * math.cos(dth)
    disc = b * b - 4.0 * (r_c * r_c - radius * radius)
    if disc < 0.0:
        return r_c
    r_hi = (-b + math.sqrt(disc)) / 2.0
    return max(r_c, min(r_outer, r_hi))


def _loft_thetas(theta0: float, theta1: float) -> list[float]:
    """Section angles, denser through the steep flare just past THETA_FACE."""
    pts = {theta0, theta1}
    # Buried root (constant 12 mm) and free tip: even spacing.
    n = LOFT_SECTIONS
    for i in range(n):
        pts.add(theta0 + i * (theta1 - theta0) / (n - 1))
    # Extra samples in the first 3 mm of arc past the lobe face.
    flare0 = max(theta0, THETA_FACE)
    flare1 = min(theta1, THETA_FACE + 3.0 * 180.0 / (math.pi * R_MID))
    if flare1 > flare0:
        for i in range(17):
            pts.add(flare0 + i * (flare1 - flare0) / 16)
    # Dense samples through the plan-view nose (free-end / catch-side).
    if NOSE_RADIUS > 0:
        _, _, th_c = _nose_params(R_OUTER, NOSE_RADIUS)
        nose0 = max(theta0, th_c)
        nose1 = min(theta1, THETA_TIP)
        if nose1 > nose0:
            for i in range(17):
                pts.add(nose0 + i * (nose1 - nose0) / 16)
    return sorted(pts)


def _add_section_profile(r_inner, r_outer, z0, z1, edge_fillet):
    """Radial-Z section: a rounded rectangle (v3.3 treatment).

    Plane X is radial (larger X = toward the hook), Y is world Z.
    The plan-view nose is applied by shrinking r_outer near the tip,
    not by changing this section's outer-bottom corner.
    """
    w = r_outer - r_inner
    h = z1 - z0
    midr = 0.5 * (r_inner + r_outer)
    midz = 0.5 * (z0 + z1)
    cap = 0.0
    if edge_fillet > 0:
        cap = min(edge_fillet, h / 2 - 1e-6, w / 2 - 1e-6)
        if cap < 0.05:
            cap = 0.0
    with Locations(((midr, midz))):
        if cap > 0:
            RectangleRounded(w, h, cap)
        else:
            Rectangle(w, h)


def _loft_tapered_band(
    r_inner,
    r_outer,
    theta0,
    theta1,
    z_clearance=0.0,
    rounded=0.0,
    z_range_fn=_z_range,
    apply_z_clearance=True,
    nose_radius=0.0,
    nose_centre_r_outer=None,
    nose_centre_radius=None,
):
    """Loft a radial-Z section along a hinge-centred arc, with curved Z taper.

    If nose_radius > 0, r_outer is cut back near the tip by a vertical
    (Z-extruded) quarter-circle tangent to the outer cylinder and to
    the free-end plane. The hole passes the tooth's centre so the
    offset stays concentric.
    """
    with BuildPart() as part:
        for th in _loft_thetas(theta0, theta1):
            z0, z1 = z_range_fn(th)
            if apply_z_clearance:
                z0 -= z_clearance
                z1 += z_clearance
            r_out = _r_outer_at(
                th, r_outer, nose_radius,
                centre_r_outer=nose_centre_r_outer,
                centre_radius=nose_centre_radius,
            )
            with BuildSketch(_radial_z_plane_at(th)):
                _add_section_profile(r_inner, r_out, z0, z1, rounded)
        loft(ruled=True)
    return part.part


def _edge_theta(edge):
    mid = edge.center()
    along = (mid.X - HINGE_XY[0]) * V_B[0] + (mid.Y - HINGE_XY[1]) * V_B[1]
    ac = (mid.X - HINGE_XY[0]) * N_B[0] + (mid.Y - HINGE_XY[1]) * N_B[1]
    return math.degrees(math.atan2(ac, along))


def make_tooth():
    """Arc tooth in the open/print pose, rooted through B's distal end lobe.

    Z follows the 8 mm scaled concave flare from B's lobe face;
    radial extents stay 80.50–85.50 mm, except for the plan-view nose
    of radius NOSE_RADIUS on the free-end / catch-side corner. Small
    edge fillets and a 1 mm treatment on leftover tip edges come last.
    """
    tooth = _loft_tapered_band(
        R_INNER, R_OUTER, THETA_ROOT, THETA_TIP,
        rounded=EDGE_FILLET, nose_radius=NOSE_RADIUS,
    )
    tip = [e for e in tooth.edges() if _edge_theta(e) > THETA_TIP - 0.15]
    if tip:
        try:
            tooth = fillet(tip, radius=TIP_FILLET)
        except Exception:
            try:
                tooth = fillet(tip, radius=EDGE_FILLET)
            except Exception:
                pass
    return tooth


def make_hole_cutter():
    """Negative arc cutter in the open/print pose, on A (closed hole, swung back).

    The cutter follows the flared tooth plus CLEARANCE per side, including
    a concentric plan-view nose (same centre as the tooth, radius
    NOSE_RADIUS + CLEARANCE). The nose is almost entirely proud of A;
    only a sliver past A's outer face is affected. In Z it is clamped
    to leave HOLE_SKIN_MIN. No extra swing slot is needed: the tooth
    and hole share the hinge axis.
    """
    closed = _loft_tapered_band(
        R_INNER - CLEARANCE,
        R_OUTER + CLEARANCE,
        THETA_HOLE_START,
        THETA_HOLE_END,
        rounded=EDGE_FILLET,
        z_range_fn=_z_range_hole,
        apply_z_clearance=False,
        nose_radius=NOSE_RADIUS + CLEARANCE,
        nose_centre_r_outer=R_OUTER,
        nose_centre_radius=NOSE_RADIUS,
    )
    return closed.rotate(_hinge_axis(), -CLOSE_ANGLE_DEG)


def make_leaf():
    """Thin snap-off mouse-ear extending distally from B's uncut apex, on the bed."""
    neck_r0 = B_TIP_R - LEAF_NECK_INSET
    neck_r1 = B_TIP_R + LEAF_NECK_OUTSET
    ear_center_r = neck_r1 + LEAF_EAR_DIAMETER / 2
    lt = math.radians(LEAF_THETA)
    ax = (V_B[0] * math.cos(lt) + N_B[0] * math.sin(lt),
          V_B[1] * math.cos(lt) + N_B[1] * math.sin(lt))
    plane = Plane(
        origin=(HINGE_XY[0], HINGE_XY[1], 0),
        x_dir=Vector(ax[0], ax[1], 0),
        z_dir=Vector(0, 0, 1),
    )
    with BuildPart() as part:
        with BuildSketch(plane):
            with Locations(((ear_center_r, 0))):
                Circle(LEAF_EAR_DIAMETER / 2)
        extrude(amount=LEAF_THICKNESS)
        with BuildSketch(plane):
            with Locations((((neck_r0 + neck_r1) / 2, 0))):
                Rectangle(neck_r1 - neck_r0, LEAF_NECK_WIDTH)
        extrude(amount=LEAF_THICKNESS)
    return part.part


def front_ramp_r(theta: float) -> float:
    """New outer radius of B's front face at a hinge angle (degrees)."""
    if theta >= FRONT_RAMP_TH_T:
        return R_OUTER + FRONT_RAMP_FLUSH_EPS
    L = FRONT_RAMP_TH_T - FRONT_RAMP_TH_S
    u = (theta - FRONT_RAMP_TH_S) / L
    h00 = 2 * u**3 - 3 * u**2 + 1
    h10 = u**3 - 2 * u**2 + u
    h01 = -2 * u**3 + 3 * u**2
    return (h00 * FRONT_RAMP_R_S + h10 * L * FRONT_RAMP_SLOPE_S
            + h01 * (R_OUTER + FRONT_RAMP_FLUSH_EPS))


def _polar_xy(r: float, theta_deg: float) -> tuple[float, float]:
    t = math.radians(theta_deg)
    return (
        HINGE_XY[0] + r * (V_B[0] * math.cos(t) + N_B[0] * math.sin(t)),
        HINGE_XY[1] + r * (V_B[1] * math.cos(t) + N_B[1] * math.sin(t)),
    )


def make_front_cutter():
    """Negative part on B: removes B outside the front ramp curve.

    Z-extruded through the full jaw height (with overrun). The inner
    edge is the ramp, r = front_ramp_r(theta); the outer edge is
    FRONT_RAMP_R_OUT, clear of the leaf ear.
    """
    from build123d import Polyline
    n = 160
    ths = [FRONT_RAMP_TH_S + i * (FRONT_RAMP_TH_END - FRONT_RAMP_TH_S) / n for i in range(n + 1)]
    inner = [_polar_xy(front_ramp_r(t), t) for t in ths]
    outer = [_polar_xy(FRONT_RAMP_R_OUT, t) for t in reversed(ths)]
    # Start just outside B's outline at TH_S so no sliver is left.
    pts = [_polar_xy(FRONT_RAMP_R_OUT, FRONT_RAMP_TH_S - 0.05)] + inner + outer
    z0 = JAW_Z_MIN - FRONT_CUTTER_OVERRUN
    with BuildPart() as part:
        with BuildSketch(Plane.XY.offset(z0)):
            with BuildLine():
                Polyline(*pts, close=True)
            make_face()
        extrude(amount=JAW_Z_MAX - JAW_Z_MIN + 2 * FRONT_CUTTER_OVERRUN)
    return part.part


def tessellate(shape, tolerance=0.05):
    verts, tris = shape.tessellate(tolerance)
    vertices = [(float(v.X), float(v.Y), float(v.Z)) for v in verts]
    triangles = [tuple(int(i) for i in t) for t in tris]
    return vertices, triangles


def _model_xml(object_id: int, object_uuid: str, object_type: str, verts, tris) -> bytes:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        " <resources>",
        f'  <object id="{object_id}" p:UUID="{object_uuid}" type="{object_type}">',
        "   <mesh>",
        "    <vertices>",
    ]
    for x, y, z in verts:
        lines.append(f'     <vertex x="{x:.8g}" y="{y:.8g}" z="{z:.8g}"/>')
    lines.append("    </vertices>")
    lines.append("   <triangles>")
    for a, b, c in tris:
        lines.append(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>')
    lines += [
        "    </triangles>",
        "   </mesh>",
        "  </object>",
        " </resources>",
        " <build/>",
        "</model>",
        "",
    ]
    return "\n".join(lines).encode("utf-8")


def _comp_transform_from_world() -> str:
    """Component transform so a world-frame mesh survives the build-item translate."""
    tx, ty, tz = BUILD_TRANSLATION
    return f"1 0 0 0 1 0 0 0 1 {-tx:.8g} {-ty:.8g} {-tz:.8g}"


def _insert_components(model_xml: str, snippets: list[str]) -> str:
    needle = "   </components>"
    if needle not in model_xml:
        raise RuntimeError("official 3dmodel.model has no </components> block")
    return model_xml.replace(needle, "".join(snippets) + needle, 1)


def _insert_relationships(rels_xml: str, snippets: list[str]) -> str:
    needle = "</Relationships>"
    return rels_xml.replace(needle, "".join(snippets) + needle, 1)


def _insert_parts(settings_xml: str, snippets: list[str]) -> str:
    close = "  </object>"
    idx = settings_xml.find(close)
    if idx < 0:
        raise RuntimeError("official model_settings.config has no object 3 close")
    return settings_xml[:idx] + "".join(snippets) + settings_xml[idx:]


def assemble_v3_3mf(tooth, hole, leaf, front, dest: Path, official: Path = OFFICIAL_3MF) -> Path:
    """Copy the official 3MF, add tooth, hole, leaf and B's front ramp cut; leave object_12 byte-identical."""
    if not official.is_file():
        raise FileNotFoundError(f"official 3MF not found: {official}")

    tooth_verts, tooth_tris = tessellate(tooth, 0.04)
    hole_verts, hole_tris = tessellate(hole, 0.04)
    leaf_verts, leaf_tris = tessellate(leaf, 0.005)
    front_verts, front_tris = tessellate(front, 0.02)
    tooth_id, hole_id, leaf_id, front_id = 4, 5, 6, 7
    front_uuid = "000c0005-81cb-4c03-9d28-80fed5dfa1dc"
    front_comp_uuid = "000c0005-b206-40ff-9872-83e8017abed1"
    tooth_uuid = "000c0002-81cb-4c03-9d28-80fed5dfa1dc"
    hole_uuid = "000c0003-81cb-4c03-9d28-80fed5dfa1dc"
    leaf_uuid = "000c0004-81cb-4c03-9d28-80fed5dfa1dc"
    tooth_comp_uuid = "000c0002-b206-40ff-9872-83e8017abed1"
    hole_comp_uuid = "000c0003-b206-40ff-9872-83e8017abed1"
    leaf_comp_uuid = "000c0004-b206-40ff-9872-83e8017abed1"
    xf = _comp_transform_from_world()
    ident = "1 0 0 0 1 0 0 0 1 0 0 0 0 0 0 1"

    tooth_model = _model_xml(tooth_id, tooth_uuid, "model", tooth_verts, tooth_tris)
    hole_model = _model_xml(hole_id, hole_uuid, "model", hole_verts, hole_tris)
    leaf_model = _model_xml(leaf_id, leaf_uuid, "model", leaf_verts, leaf_tris)
    front_model = _model_xml(front_id, front_uuid, "model", front_verts, front_tris)

    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(official) as src, zipfile.ZipFile(dest, "w") as out:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == "3D/3dmodel.model":
                text = data.decode("utf-8")
                comps = [
                    f'    <component p:path="/3D/Objects/object_13.model" '
                    f'objectid="{tooth_id}" p:UUID="{tooth_comp_uuid}" transform="{xf}" />\n',
                    f'    <component p:path="/3D/Objects/object_14.model" '
                    f'objectid="{hole_id}" p:UUID="{hole_comp_uuid}" transform="{xf}" />\n',
                    f'    <component p:path="/3D/Objects/object_15.model" '
                    f'objectid="{leaf_id}" p:UUID="{leaf_comp_uuid}" transform="{xf}" />\n',
                    f'    <component p:path="/3D/Objects/object_16.model" '
                    f'objectid="{front_id}" p:UUID="{front_comp_uuid}" transform="{xf}" />\n',
                ]
                data = _insert_components(text, comps).encode("utf-8")
            elif info.filename == "3D/_rels/3dmodel.model.rels":
                text = data.decode("utf-8")
                rels = [
                    ' <Relationship Target="/3D/Objects/object_13.model" '
                    'Id="rel-2" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n',
                    ' <Relationship Target="/3D/Objects/object_14.model" '
                    'Id="rel-3" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n',
                    ' <Relationship Target="/3D/Objects/object_15.model" '
                    'Id="rel-4" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n',
                    ' <Relationship Target="/3D/Objects/object_16.model" '
                    'Id="rel-5" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n',
                ]
                data = _insert_relationships(text, rels).encode("utf-8")
            elif info.filename == "Metadata/model_settings.config":
                text = data.decode("utf-8")
                parts = [
                    f'    <part id="{tooth_id}" subtype="normal_part">\n'
                    f'      <metadata key="name" value="thumb-release-tooth"/>\n'
                    f'      <metadata key="matrix" value="{ident}"/>\n'
                    f'    </part>\n',
                    f'    <part id="{hole_id}" subtype="negative_part">\n'
                    f'      <metadata key="name" value="thumb-release-hole"/>\n'
                    f'      <metadata key="matrix" value="{ident}"/>\n'
                    f'    </part>\n',
                    f'    <part id="{leaf_id}" subtype="normal_part">\n'
                    f'      <metadata key="name" value="bed-adhesion-leaf"/>\n'
                    f'      <metadata key="matrix" value="{ident}"/>\n'
                    f'    </part>\n',
                    f'    <part id="{front_id}" subtype="negative_part">\n'
                    f'      <metadata key="name" value="jaw-B-front-ramp"/>\n'
                    f'      <metadata key="matrix" value="{ident}"/>\n'
                    f'    </part>\n',
                ]
                data = _insert_parts(text, parts).encode("utf-8")
            if info.filename.endswith((".model", ".rels", ".config", ".xml")):
                out.writestr(info.filename, data, compress_type=ZIP_DEFLATED)
            else:
                out.writestr(info, data)
        out.writestr("3D/Objects/object_13.model", tooth_model, compress_type=ZIP_DEFLATED)
        out.writestr("3D/Objects/object_14.model", hole_model, compress_type=ZIP_DEFLATED)
        out.writestr("3D/Objects/object_15.model", leaf_model, compress_type=ZIP_DEFLATED)
        out.writestr("3D/Objects/object_16.model", front_model, compress_type=ZIP_DEFLATED)
    return dest


def measurements():
    z_root = (Z_BOT_ROOT, Z_TOP_ROOT)
    z_tip = (Z_BOT_TIP, Z_TOP_TIP)
    z_face = _z_range(THETA_FACE)
    z_a_inner = _z_range(A_INNER_THETA)
    z_a_outer = _z_range(A_OUTER_THETA)
    hole_a_inner = _z_range_hole(A_INNER_THETA)
    hole_a_outer = _z_range_hole(A_OUTER_THETA)
    tooth_arc = math.radians(THETA_TIP - THETA_ROOT) * R_MID
    through_a = math.radians(A_OUTER_THETA - A_INNER_THETA) * R_MID
    hole_arc = math.radians(THETA_HOLE_END - THETA_HOLE_START) * R_MID
    hole_radial = (R_OUTER + CLEARANCE) - (R_INNER - CLEARANCE)
    hole_height_a_inner = hole_a_inner[1] - hole_a_inner[0]
    hole_height_a_outer = hole_a_outer[1] - hole_a_outer[0]
    unclamped_inner = (
        z_a_inner[0] - CLEARANCE,
        z_a_inner[1] + CLEARANCE,
    )
    neck_r0 = B_TIP_R - LEAF_NECK_INSET
    neck_r1 = B_TIP_R + LEAF_NECK_OUTSET
    ear_center_r = neck_r1 + LEAF_EAR_DIAMETER / 2
    return {
        "lobe_width": LOBE_WIDTH,
        "lobe_along": LOBE_ALONG,
        "lobe_tip_rel": B_TIP_R - LOBE_ALONG,
        "lobe_underside_ac": LOBE_UNDERSIDE_AC,
        "r_mid": R_MID,
        "r_inner": R_INNER,
        "r_outer": R_OUTER,
        "tooth_radial": TOOTH_RADIAL,
        "tooth_z": TOOTH_Z,
        "tip_z": TIP_Z,
        "tooth_z_root": z_root,
        "tooth_z_tip": z_tip,
        "theta_root": THETA_ROOT,
        "theta_tip": THETA_TIP,
        "theta_a_inner": A_INNER_THETA,
        "theta_a_outer": A_OUTER_THETA,
        "theta_hole_start": THETA_HOLE_START,
        "theta_hole_end": THETA_HOLE_END,
        "tooth_arc_length": tooth_arc,
        "through_bottom_snout": through_a,
        "root_ac_start": ROOT_AC_START,
        "tip_protrusion": TIP_PROTRUSION,
        "clearance_per_side": CLEARANCE,
        "hole_arc_length": hole_arc,
        "hole_radial": hole_radial,
        "theta_face": THETA_FACE,
        "tooth_z_face": z_face,
        "tooth_z_a_inner": z_a_inner,
        "tooth_z_a_outer": z_a_outer,
        "hole_z_a_inner": hole_a_inner,
        "hole_z_a_outer": hole_a_outer,
        "hole_height_at_inner_face": hole_height_a_inner,
        "hole_height_at_outer_face": hole_height_a_outer,
        "hole_skin_min": HOLE_SKIN_MIN,
        "unclamped_hole_a_inner": unclamped_inner,
        "unclamped_skin_a_inner": unclamped_inner[0],
        "close_angle_deg": CLOSE_ANGLE_DEG,
        "edge_fillet": EDGE_FILLET,
        "tip_fillet": TIP_FILLET,
        "nose_radius": NOSE_RADIUS,
        "z_center": Z_CENTER,
        "z_height": Z_HEIGHT,
        "leaf_thickness": LEAF_THICKNESS,
        "leaf_ear_diameter": LEAF_EAR_DIAMETER,
        "leaf_neck_width": LEAF_NECK_WIDTH,
        "leaf_neck_inset": LEAF_NECK_INSET,
        "leaf_neck_outset": LEAF_NECK_OUTSET,
        "leaf_neck_r": (neck_r0, neck_r1),
        "leaf_ear_center_r": ear_center_r,
    }


def report_measurements():
    m = measurements()
    zr0, zr1 = m["tooth_z_root"]
    zt0, zt1 = m["tooth_z_tip"]
    lines = [
        "Thumb-release measurements v3.8 (mm unless noted):",
        f"  Top snout (jaw B) distal end lobe at along={m['lobe_along']:.2f} "
        f"({m['lobe_tip_rel']:.2f} mm from B tip), underside ac={m['lobe_underside_ac']:.2f}",
        f"  Lobe plan width: {m['lobe_width']:.2f}",
        f"  Arc shank centred on the hinge, r={m['r_inner']:.2f} .. {m['r_outer']:.2f} "
        f"({m['tooth_radial']:.2f} radial, fatter 2 mm toward the hinge only)",
        f"  Z flare (concave, Z only, symmetric about z=6, flanks grown {FLANK_GROWTH:.2f} each side): "
        f"{zr1-zr0:.2f} mm at B face (theta {m['theta_face']:.3f}°, z = {zr0:.2f} .. {zr1:.2f}) "
        f"to tip {m['tip_z']:.2f} (z = {zt0:.2f} .. {zt1:.2f}), stretched onto the 4.5 mm tip",
        f"  Theta {m['theta_root']:.3f} .. {m['theta_tip']:.3f} deg from V_B "
        f"(flare from {m['theta_face']:.3f})",
        f"  Arc length {m['tooth_arc_length']:.2f}; through the bottom snout "
        f"{m['through_bottom_snout']:.2f} (at r=84); tip protrusion {m['tip_protrusion']:.2f}",
        f"  Tooth at A inner: z = {m['tooth_z_a_inner'][0]:.2f} .. {m['tooth_z_a_inner'][1]:.2f} "
        f"(height {m['tooth_z_a_inner'][1]-m['tooth_z_a_inner'][0]:.2f}); "
        f"at A outer: z = {m['tooth_z_a_outer'][0]:.2f} .. {m['tooth_z_a_outer'][1]:.2f} "
        f"(height {m['tooth_z_a_outer'][1]-m['tooth_z_a_outer'][0]:.2f})",
        f"  Hole clearance: {m['clearance_per_side']:.2f} per side (parameter CLEARANCE)",
        f"  Hole: r {m['r_inner']-m['clearance_per_side']:.2f} .. "
        f"{m['r_outer']+m['clearance_per_side']:.2f}, "
        f"theta {m['theta_hole_start']:.3f} .. {m['theta_hole_end']:.3f} deg "
        f"({m['hole_arc_length']:.2f} mm of arc at r=84); "
        f"Z clamped to leave {m['hole_skin_min']:.2f} mm skin (two slicer "
        f"perimeters), so height "
        f"{m['hole_height_at_inner_face']:.2f} at A's inner face "
        f"(z = {m['hole_z_a_inner'][0]:.2f} .. {m['hole_z_a_inner'][1]:.2f}) "
        f"and {m['hole_height_at_outer_face']:.2f} at the hole end "
        f"(z = {m['hole_z_a_outer'][0]:.2f} .. {m['hole_z_a_outer'][1]:.2f}). "
        f"Unclamped at A's inner face: "
        f"{m['unclamped_hole_a_inner'][0]:.2f} .. {m['unclamped_hole_a_inner'][1]:.2f} "
        f"(skin {m['unclamped_skin_a_inner']:.2f} mm). "
        f"At the root the floor binds and leaves {ROOT_CLEARANCE_MIN:.2f} mm "
        f"clearance (v3.6 precedent).",
        f"  Closed pose: relative jaw angle {m['close_angle_deg']:.1f}° about the true pin; "
        f"edge fillet {m['edge_fillet']:.2f}, plan-view nose {m['nose_radius']:.2f}, tip fillet {m['tip_fillet']:.2f}",
        f"  Leaf (snap-off mouse-ear at B tip): {m['leaf_ear_diameter']:.2f} Ø × "
        f"{m['leaf_thickness']:.2f} thick, neck {m['leaf_neck_width']:.2f} wide, "
        f"from r {m['leaf_neck_r'][0]:.2f} to {m['leaf_neck_r'][1]:.2f} "
        f"(ear centre r={m['leaf_ear_center_r']:.2f}), axis at theta {LEAF_THETA:.2f}°",
        f"  Front ramp on B: theta {FRONT_RAMP_TH_S:.3f}° (r {FRONT_RAMP_R_S:.3f}) to "
        f"{FRONT_RAMP_TH_T:.3f}° (r {R_OUTER:.2f}, flush with the tooth), Z-extruded",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--no-preview",
        action="store_true",
        help="Export without opening the CAD viewer",
    )
    args = parser.parse_args(argv)

    EXPORT.mkdir(parents=True, exist_ok=True)
    tooth = make_tooth()
    tooth_size = tooth.bounding_box().size
    export_part.require_span(
        tooth_size.Z, tooth_size.Y, TOOTH_Z, THUMB_PLAN_LENGTH_MM, what="thumb tooth",
    )
    hole = make_hole_cutter()
    leaf = make_leaf()
    front = make_front_cutter()
    tooth_stl = EXPORT / "thumb-release-tooth.stl"
    tooth_step = EXPORT / "thumb-release-tooth.step"
    hole_stl = EXPORT / "thumb-release-hole.stl"
    hole_step = EXPORT / "thumb-release-hole.step"
    leaf_stl = EXPORT / "thumb-release-leaf.stl"
    leaf_step = EXPORT / "thumb-release-leaf.step"
    export_part.export_stl(tooth, str(tooth_stl))
    export_part.export_step(tooth, str(tooth_step))
    export_part.export_stl(hole, str(hole_stl))
    export_part.export_step(hole, str(hole_step))
    export_part.export_stl(leaf, str(leaf_stl), tolerance=0.005)
    export_part.export_step(leaf, str(leaf_step))
    front_stl = EXPORT / "jaw-B-front-ramp-cut.stl"
    export_part.export_stl(front, str(front_stl))
    v3_3mf = assemble_v3_3mf(tooth, hole, leaf, front, EXPORT / "crocodile-clip-v3.8.3mf")
    print(report_measurements())
    print(f"  Tooth volume: {tooth.volume:.2f} mm³  bbox {tooth.bounding_box()}")
    print(f"  Hole cutter volume: {hole.volume:.2f} mm³  bbox {hole.bounding_box()}")
    print(f"  Leaf volume: {leaf.volume:.2f} mm³  bbox {leaf.bounding_box()}")
    print(f"  Front ramp cutter volume: {front.volume:.2f} mm³  bbox {front.bounding_box()}")
    print(f"  Flank growth {FLANK_GROWTH:.3f} per side; root z {Z_BOT_ROOT:.2f}..{Z_TOP_ROOT:.2f}; tip z {Z_BOT_TIP:.2f}..{Z_TOP_TIP:.2f}")
    for path in (tooth_stl, tooth_step, hole_stl, hole_step, leaf_stl, leaf_step, front_stl, v3_3mf):
        print(f"  Wrote {path}")
    if not args.no_preview:
        export_part.preview(tooth, hole, leaf)


if __name__ == "__main__":
    main()
