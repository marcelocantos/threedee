# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Register the CrealityScan mesh of the dress-dummy foot into the part frame.

Needs trimesh, so run it with an interpreter that has it (typically
``~/.py/bin/python``), not the project ``uv`` environment:

    ~/.py/bin/python projects/dress-dummy-foot/register_scan.py

Writes ``export/scan-registered.stl`` (bow flattened, part frame) and
``export/scan-registered-raw.stl`` (same frame, bow kept), plus
``export/registration.json`` with the fitted numbers.

Part frame (matches dress_dummy_foot.py): X along the long straight
mounting edge, Y towards the top edge, Z up from the underside. The scan
is a single top-side pass, so Z = 0 is inferred. The board is the flat
reference; Z is then set so the web's top face sits at
FLOOR_ABOVE_UNDERSIDE, from the model's web top (4.2 mm plate on 2.65 mm underside ribs).

Steps:
1. Drop the small loose component (a strip of marker board).
2. PCA, then refine the normal to the area-weighted mean of the
   up-facing faces (the pocket floors and rib tops).
3. Fit the marker-board plane (the trimmed board band round the part).
4. Fit a quadratic surface to the pocket floor. The floor is bowed about
   3.6 mm above the board in the middle, with both ends on the board;
   subtracting that surface flattens the bow.
5. Fit the mounting edge's outer face and rotate it onto X.
6. Shift so the bottom-left corner of the outline is the origin and the
   underside wall tips are Z = 0 (web top at FLOOR_ABOVE_UNDERSIDE).
"""

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCAN = HERE / "scan" / "dress-dummy-foot-scan.stl"
OUT = HERE / "export"

FLOOR_ABOVE_UNDERSIDE = 6.85  # web top above the underside wall tips: 2.65 + 4.2 (v6: 9.5 mm total, 4.2 mm plate kept, ribs trimmed equally).
                              # The scan's walls and ribs are still the original ~3.1 mm, so they will stand above the trimmed model.
ORIGIN_UV = (-102.5, -4.6)   # MEASURED scan: outline's bottom-left corner in the rotated frame

# Reviewed ceilings, mm. Not the RMS of the cloud being fitted.
BOARD_RMS_CEILING_MM = 1.0
FLOOR_RMS_CEILING_MM = 1.0
EDGE_RMS_CEILING_MM = 1.0


def fit_plane(points):
    """Least-squares plane and the inlier RMS, the same rejection main uses."""
    q = np.asarray(points, float)
    if len(q) < 3:
        raise SystemExit("a plane fit needs at least three points")
    sel = np.ones(len(q), dtype=bool)
    coef = None
    residual = None
    for _ in range(4):
        chosen = q[sel]
        design = np.c_[chosen[:, 0], chosen[:, 1], np.ones(len(chosen))]
        coef = np.linalg.lstsq(design, chosen[:, 2], rcond=None)[0]
        residual = q[:, 2] - (q[:, :2] @ coef[:2] + coef[2])
        spread = float(residual[sel].std())
        if spread == 0.0:
            return coef, spread
        nxt = np.abs(residual) < 2.5 * spread
        if int(nxt.sum()) < 3:
            return coef, spread
        sel = nxt
    return coef, float(residual[sel].std())


def plane_rms(points) -> float:
    return fit_plane(points)[1]


def require_rms(label, rms, ceiling):
    if rms > ceiling:
        raise SystemExit(f"{label} RMS {rms} mm exceeds {ceiling}")


def commit_board(points, write):
    """Fit the board, refuse a bad plane, and only then let the caller write."""
    require_rms("board plane", plane_rms(points), BOARD_RMS_CEILING_MM)
    write()


def main():
    import trimesh

    mesh = trimesh.load(SCAN)
    parts = sorted(mesh.split(only_watertight=False), key=lambda c: -len(c.faces))
    main_c, scrap = parts[0], parts[1] if len(parts) > 1 else None

    v = main_c.vertices
    c0 = v.mean(0)
    _, _, vt = np.linalg.svd(v - c0, full_matrices=False)
    vt[2] *= -1
    vt[1] *= -1
    n, w = main_c.face_normals, main_c.area_faces
    z = vt[2]
    for it in range(6):
        sel = (n @ z) > np.cos(np.radians(15 if it < 3 else 6))
        z = (n[sel] * w[sel, None]).sum(0)
        z /= np.linalg.norm(z)
    x = vt[0] - (vt[0] @ z) * z
    x /= np.linalg.norm(x)
    basis = np.vstack([x, np.cross(z, x), z])

    def frame(pts):
        return (pts - c0) @ basis.T

    # Sample the surface for fitting.
    pts, fi = trimesh.sample.sample_surface_even(main_c, 400000, seed=1)
    p = frame(pts)
    nz = main_c.face_normals[fi] @ basis[2]

    # Board plane: up-facing points well below the part, plus the scrap strip.
    board = [p[(p[:, 2] < -4.5) & (nz > 0.95)]]
    if scrap is not None:
        board.append(frame(trimesh.sample.sample_surface_even(scrap, 60000, seed=1)[0]))
    board = np.vstack(board)

    bp, board_rms = fit_plane(board)
    require_rms("board plane", board_rms, BOARD_RMS_CEILING_MM)

    def height(q):
        return q[:, 2] - (q[:, :2] @ bp[:2] + bp[2])

    h = height(p)

    def quad(xx, yy):
        return np.c_[np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy]

    # Floor: start from a parabola along x through the low cluster, then refine.
    xb = np.arange(-90, 151, 30.0)
    fb = [np.percentile(h[(np.abs(p[:, 0] - xx) < 2) & (nz > 0.95) & (h > 2)], 10) for xx in xb]
    s0 = np.polyval(np.polyfit(xb, fb, 2), p[:, 0])
    sel = (nz > 0.97) & (np.abs(h - s0) < 1.0)
    for _ in range(5):
        co = np.linalg.lstsq(quad(p[sel, 0], p[sel, 1]), h[sel], rcond=None)[0]
        r = h - quad(p[:, 0], p[:, 1]) @ co
        sel = (nz > 0.97) & (np.abs(r) < 0.6)
    floor_rms = float(r[sel].std())

    # Mounting edge: lowest-y side-face points along x.
    side = (np.abs(nz) < 0.5) & (r > -5)
    ex, ey = [], []
    for xx in np.arange(-80, 125, 2.0):
        s = side & (np.abs(p[:, 0] - xx) < 1)
        if s.sum() < 5:
            continue
        ys = p[s, 1]
        y0 = np.percentile(ys, 1)
        ex.append(xx)
        ey.append(np.median(ys[ys < y0 + 0.6]))
    k, b = np.polyfit(ex, ey, 1)
    th = np.arctan(k)
    edge_rms = float(np.std(np.array(ey) - (k * np.array(ex) + b)))
    require_rms("floor surface", floor_rms, FLOOR_RMS_CEILING_MM)
    require_rms("mounting edge", edge_rms, EDGE_RMS_CEILING_MM)

    def to_part(pts_scan, flatten):
        q = frame(pts_scan)
        hh = height(q)
        if flatten:
            hh = hh - quad(q[:, 0], q[:, 1]) @ co + FLOOR_ABOVE_UNDERSIDE
        cs, sn = np.cos(th), np.sin(th)
        u = q[:, 0] * cs + (q[:, 1] - b) * sn
        vv = -q[:, 0] * sn + (q[:, 1] - b) * cs
        return np.c_[u - ORIGIN_UV[0], vv - ORIGIN_UV[1], hh]

    OUT.mkdir(exist_ok=True)
    for flatten, name in [(True, "scan-registered.stl"), (False, "scan-registered-raw.stl")]:
        trimesh.Trimesh(to_part(main_c.vertices, flatten), main_c.faces, process=False).export(OUT / name)

    # Bow: floor height above the board along the mounting edge.
    xs = np.linspace(-100, 160, 27)
    bow = quad(xs, np.zeros_like(xs)) @ co
    info = {
        "board_plane_rms_mm": round(board_rms, 3),
        "floor_surface_rms_mm": round(floor_rms, 3),
        "mounting_edge_line_rms_mm": round(edge_rms, 3),
        "floor_above_board_min_max_mm": [round(float(bow.min()), 2), round(float(bow.max()), 2)],
        "bow_mm": round(float(bow.max() - bow.min()), 2),
    }
    (OUT / "registration.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
