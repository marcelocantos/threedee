# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Elongated ("long") Crazy Crocodile Clip: v3.8 stretched by splicing teeth.

v3.8 (thumb_release.py) is not touched. This script imports it and
re-targets its tooth, hole, front ramp and leaf at the stretched geometry.

Stretching. Both official jaws are exact prisms along d = (cos a, sin a)
in the hinge frame (a = atan(0.0378) = 2.1647 deg from V_B); the outer
edges and the tooth crest lines run along d, and the teeth repeat every
TOOTH_PITCH = 6.7560 mm along d (6.7512 mm along V_B; measured crest to
crest on both jaws, and half a pitch apart between the jaws, so the
teeth stay interlocked after any whole number of periods). Each jaw is
cut by planes perpendicular to d at s = SEAM_S0 and SEAM_S0 + pitch
(s measured from the hinge centre; 68.0 to 74.756 mm lies between the
logo text, which ends at 61.5 mm, and the thumb-release lobe, which
starts at about 83.5 mm). N_TEETH + 1 copies of that one-period slab are
fused (each overlaps its neighbours by SEAM_OVERLAP at both ends so the
union is a single solid), and the distal part is moved N_TEETH * pitch
along d. Jaw A is moved in its latched (rotated 180 deg) frame so both
jaws shift by the same vector and the latch geometry stays registered.

Because the distal part moves along d, it also moves sideways by
N * pitch * sin(a) (about 7.4 mm at N = 29) relative to V_B. The tooth
and its hole are hinge-centred arcs, so their radius is regenerated: the
v3.8 module-level constants are overridden (radii + rho, angles remapped
so lateral lengths are kept, front-ramp end point and slope taken from
the exactly translated B outline) before make_tooth() etc. are called.

Run from the repo root:

    uv run --frozen --offline python projects/crocodile-clip/crocodile_clip_long.py
    ... --n 29 | --target-length 560 | --open-angle 15 | --no-step
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from zipfile import ZIP_DEFLATED

import manifold3d as m3
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clip_gates  # noqa: E402
import thumb_release as tr  # noqa: E402  (v3.8, unchanged)

import types  # noqa: E402

# v3.8 values, captured before any override so derive() is idempotent.
V38 = types.SimpleNamespace(**{n: getattr(tr, n) for n in (
    "R_INNER",
    "R_OUTER",
    "R_MID",
    "LOBE_ALONG",
    "THETA_ROOT",
    "THETA_FACE",
    "THETA_TIP",
    "THETA_HOLE_START",
    "THETA_HOLE_END",
    "A_INNER_THETA",
    "A_OUTER_THETA",
    "FRONT_RAMP_TH_S",
    "FRONT_RAMP_R_S",
    "FRONT_RAMP_SLOPE_S",
    "FRONT_RAMP_TH_T",
    "FRONT_RAMP_TH_END",
    "FRONT_RAMP_R_OUT",
    "LEAF_THETA",
    "B_TIP_R",
    "LEAF_NECK_INSET")})


# ---------------------------------------------------------------- parameters
N_TEETH = 29               # inserted tooth periods (core setting)
TARGET_LENGTH_MM = None    # closed clip length; if set, N_TEETH = round((T - L0) / pitch)
OPEN_ANGLE_DEG = 15.0      # jaw opening for the print layout; auto-reduced only if it misses the bed
BED_MM = 256.0             # Bambu X1C
BED_MARGIN_MM = 4.0        # keep-out per side
SEAM_S0 = 68.0             # first seam, mm along d from the hinge centre
TOOTH_PITCH = 6.7560       # mm along d, measured on both v3.8 jaws
PRISM_SLOPE = 0.03780      # tan(a): tilt of the jaw prism axis from V_B (measured)
SEAM_OVERLAP = 0.30        # mm of overlap between fused slabs
MESH_TOL = 0.01            # mm, boolean merge tolerance (the source mesh repeats to ~3 um)
CLOSED_LENGTH_V38 = None   # filled by measure_v38_lengths()
RHO_AIR_G_MM3 = None

ALPHA = math.atan(PRISM_SLOPE)
H = np.array(tr.HINGE_XY)
VB = np.array(tr.V_B)
NB = np.array(tr.N_B)
E_D = math.cos(ALPHA) * VB + math.sin(ALPHA) * NB   # jaw axis (world xy)
BUILD_T = np.array(tr.BUILD_TRANSLATION)
OFFICIAL_3MF = tr.OFFICIAL_3MF
EXPORT = tr.EXPORT / "long"


# ------------------------------------------------------------------- helpers
def rot_xy(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s], [s, c]])


def rotate_about_hinge(V: np.ndarray, deg: float) -> np.ndarray:
    out = V.copy()
    out[:, :2] = (V[:, :2] - H) @ rot_xy(deg).T + H
    return out


def polar(xy):
    d = np.asarray(xy, float) - H
    a, c = d @ VB, d @ NB
    return math.hypot(a, c), math.degrees(math.atan2(c, a))


def to_manifold(V, F, tol=MESH_TOL):
    return m3.Manifold(m3.Mesh64(vert_properties=np.asarray(V, np.float64),
                                 tri_verts=np.asarray(F, np.uint32), tolerance=tol))


def from_manifold(M):
    me = M.to_mesh64()
    return np.asarray(me.vert_properties, np.float64)[:, :3], np.asarray(me.tri_verts, np.int64)


def snap_mesh(V, F, grid=1e-3):
    """Snap vertices to a 1 um grid, weld, and drop collapsed triangles.

    Keeps the mesh closed through float32 STL / %.8g 3MF rounding: float32 resolves about 3e-5 mm
    at 350 mm, so vertices that are a grid step apart cannot merge or cross on export.
    """
    Q = np.round(np.asarray(V, np.float64) / grid).astype(np.int64)
    u, inv = np.unique(Q, axis=0, return_inverse=True)
    G = inv.reshape(-1)[np.asarray(F)]
    keep = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])
    G = G[keep]
    used = np.unique(G)
    remap = -np.ones(len(u), np.int64)
    remap[used] = np.arange(len(used))
    return (u[used] * grid).astype(np.float64), remap[G]


def is_closed(V, F):
    """Every undirected edge shared by exactly two triangles, checked after float32 rounding."""
    V32 = np.asarray(V, np.float32)
    _, inv = np.unique(V32, axis=0, return_inverse=True)
    G = inv.reshape(-1)[np.asarray(F)]
    e = np.sort(np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]), axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    return bool((counts == 2).all())


def mesh_volume(V, F):
    T = V[F]
    return float(np.einsum("ij,ij->", T[:, 0], np.cross(T[:, 1], T[:, 2])) / 6.0)


def export_mesh(M):
    """(V, F, grid) of the manifold with the coarsest weld grid that stays closed after float32 rounding.

    The raw float64 output closes in float32 for most parts; where two vertices land closer than
    float32 resolution (3e-5 mm at 350 mm) the smallest working snap grid is used instead.
    """
    V, F = from_manifold(M)
    if is_closed(V, F):
        return V, F, None
    for grid in (1e-5, 3e-5, 1e-4, 2e-4, 5e-4, 1e-3):
        V2, F2 = snap_mesh(V, F, grid)
        if is_closed(V2, F2) and abs(mesh_volume(V2, F2) - M.volume()) < 0.05:
            return V2, F2, grid
    return V, F, -1.0


def write_stl(path, V, F):
    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    rec = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as f:
        f.write(b"crocodile-clip-long".ljust(80, b" "))
        f.write(np.uint32(len(F)).tobytes())
        f.write(rec.tobytes())


def shape_to_manifold(shape, tol=0.02):
    verts, tris = shape.tessellate(tol)
    V = np.array([[v.X, v.Y, v.Z] for v in verts])
    F = np.array(tris)
    key = np.round(V, 6)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    F = inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return to_manifold(u, F, 1e-5)


# --------------------------------------------------------- official jaw meshes
def load_official_jaws(path: Path = OFFICIAL_3MF):
    """Jaw A and jaw B (world frame, print pose) from the official 3MF clip mesh."""
    ns = {"c": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    z = zipfile.ZipFile(path)
    obj = ET.fromstring(z.read("3D/Objects/object_12.model"))
    o = next(e for e in obj.iterfind(".//c:object", ns) if e.get("id") == "1")
    V = np.array([[float(v.get(k)) for k in "xyz"] for v in o.iterfind(".//c:vertex", ns)])
    F = np.array([[int(t.get(k)) for k in ("v1", "v2", "v3")] for t in o.iterfind(".//c:triangle", ns)])
    mdl = ET.fromstring(z.read("3D/3dmodel.model"))
    comp = next(c for c in mdl.iterfind(".//c:component", ns) if c.get("objectid") == "1")
    M = np.array([float(x) for x in comp.get("transform").split()]).reshape(4, 3)
    item = next(iter(mdl.iterfind(".//c:item", ns)))
    It = np.array([float(x) for x in item.get("transform").split()]).reshape(4, 3)
    W = (V @ M[:3] + M[3]) @ It[:3] + It[3]
    parts = to_manifold(W, F, 1e-6).decompose()
    parts = sorted(parts, key=lambda p: -p.volume())[:2]   # A (7071 mm3), B (6963 mm3)
    return parts[0], parts[1]


# ------------------------------------------------------------ splice geometry
def plane_normal():
    return [float(E_D[0]), float(E_D[1]), 0.0]


def plane_offset(s):
    return float(E_D @ H + s)


def keep_s_ge(M, s):
    return M.trim_by_plane(plane_normal(), plane_offset(s))


def keep_s_le(M, s):
    return M.trim_by_plane([-v for v in plane_normal()], -plane_offset(s))


def shifted(M, dist_mm, sign=1.0):
    v = sign * dist_mm * E_D
    return M.translate([float(v[0]), float(v[1]), 0.0])


def splice(M, n, sign=1.0, s0=SEAM_S0, p=TOOTH_PITCH, eps=SEAM_OVERLAP):
    """Insert n periods into jaw M. sign = +1 for B (and A latched), -1 for A in print pose."""
    def band(lo, hi):
        return keep_s_le(keep_s_ge(M, lo), hi)
    # A is spliced in its latched frame by the caller; here s runs along +E_D for sign=+1
    prox = keep_s_le(M, s0)
    seg = band(s0 - eps, s0 + p + eps)
    dist = keep_s_ge(M, s0 + p)
    parts = [prox] + [shifted(seg, k * p) for k in range(n + 1)] + [shifted(dist, n * p)]
    U = m3.Manifold.batch_boolean(parts, m3.OpType.Add).set_tolerance(MESH_TOL).simplify()
    comps = U.decompose()
    return max(comps, key=lambda c: c.volume()), len(comps)


def rotate_manifold_about_hinge(M, deg):
    return (M.translate([-H[0], -H[1], 0.0]).rotate([0, 0, deg]).translate([H[0], H[1], 0.0]))


def periodicity_error(M, s0=SEAM_S0, p=TOOTH_PITCH):
    """Volume of the symmetric difference of two adjacent one-period slabs (mm3)."""
    a = keep_s_le(keep_s_ge(M, s0), s0 + p)
    b = shifted(keep_s_le(keep_s_ge(M, s0 + p), s0 + 2 * p), -p)
    return (a - b).volume() + (b - a).volume(), a.volume()


# ------------------------------------------------ stretched thumb-release geometry
def _basis(theta_deg):
    t = math.radians(theta_deg)
    er = VB * math.cos(t) + NB * math.sin(t)
    et = -VB * math.sin(t) + NB * math.cos(t)
    return er, et


def derive(n):
    """All v3.8 constants re-targeted at n inserted periods (see module docstring)."""
    L = n * TOOTH_PITCH
    delta = L * E_D

    def tr_pt(r, th):
        return polar(np.array(tr._polar_xy(r, th)) + delta)

    r_t, th_t = tr_pt(V38.R_OUTER, V38.FRONT_RAMP_TH_T)
    rho = r_t - V38.R_OUTER
    k = V38.R_MID / (V38.R_MID + rho)

    def f(th):
        return th_t + (th - V38.FRONT_RAMP_TH_T) * k

    # front ramp start: exact image of B's end outline point and tangent
    r_s, th_s = tr_pt(V38.FRONT_RAMP_R_S, V38.FRONT_RAMP_TH_S)
    er0, et0 = _basis(V38.FRONT_RAMP_TH_S)
    T = V38.FRONT_RAMP_SLOPE_S * er0 + V38.FRONT_RAMP_R_S * math.radians(1.0) * et0   # d/d(theta deg)
    er1, et1 = _basis(th_s)
    slope_s = (T @ er1) / (T @ et1) * r_s * math.radians(1.0)
    # leaf neck start
    neck_r0 = V38.B_TIP_R - V38.LEAF_NECK_INSET
    r_l, th_l = tr_pt(neck_r0, V38.LEAF_THETA)
    ov = {
        "R_INNER": V38.R_INNER + rho, "R_OUTER": V38.R_OUTER + rho, "R_MID": V38.R_MID + rho,
        "LOBE_ALONG": V38.LOBE_ALONG + rho,
        "THETA_ROOT": f(V38.THETA_ROOT), "THETA_FACE": f(V38.THETA_FACE), "THETA_TIP": f(V38.THETA_TIP),
        "THETA_HOLE_START": f(V38.THETA_HOLE_START), "THETA_HOLE_END": f(V38.THETA_HOLE_END),
        "A_INNER_THETA": f(V38.A_INNER_THETA), "A_OUTER_THETA": f(V38.A_OUTER_THETA),
        "FRONT_RAMP_TH_S": th_s, "FRONT_RAMP_R_S": r_s, "FRONT_RAMP_SLOPE_S": slope_s,
        "FRONT_RAMP_TH_T": th_t, "FRONT_RAMP_TH_END": f(V38.FRONT_RAMP_TH_END),
        "FRONT_RAMP_R_OUT": V38.FRONT_RAMP_R_OUT + rho,
        "LEAF_THETA": th_l, "B_TIP_R": r_l + V38.LEAF_NECK_INSET,
    }
    info = dict(n=n, length_along_d=L, lateral_shift_vb=float(delta @ NB), axial_shift_vb=float(delta @ VB),
                rho=rho, k=k, theta_ref=th_t, th_s=th_s, r_s=r_s, slope_s=slope_s, theta_leaf=th_l)
    return ov, info


def configure_v38_module(n):
    ov, info = derive(n)
    for name, value in ov.items():
        setattr(tr, name, value)
    return ov, info


def build_cad(n):
    configure_v38_module(n)
    return dict(tooth=tr.make_tooth(), hole=tr.make_hole_cutter(), leaf=tr.make_leaf(),
                front=tr.make_front_cutter())


# ----------------------------------------------------------------- lengths
def v38_closed_length():
    """Closed clip length along d: bbox extent of (A latched, B) in the d direction, v3.8."""
    A, B = load_official_jaws()
    VA, _ = from_manifold(A)
    VBm, _ = from_manifold(B)
    VA = rotate_about_hinge(VA, 180.0)
    pts = np.vstack([VA[:, :2], VBm[:, :2]]) - H
    s = pts @ E_D
    return float(s.max() - s.min())


def length_for_n(n, l0=None):
    l0 = v38_closed_length() if l0 is None else l0
    return l0 + n * TOOTH_PITCH


def n_for_length(target, l0=None):
    l0 = v38_closed_length() if l0 is None else l0
    return max(0, round((target - l0) / TOOTH_PITCH))


def tip_polar(M, sign=-1.0, zmax=0.40):
    """(r, theta) of a jaw's far tip in the current pose.

    sign = +1 is B (max s along d); sign = -1 is print-pose A (min s). Bed
    vertices are preferred so the neck meets the first layer.
    """
    V, _ = from_manifold(M)
    bed = V[V[:, 2] <= zmax]
    if len(bed) < 10:
        bed = V
    s = ((bed[:, :2] - H) @ E_D) * sign
    return polar(bed[int(s.argmax())][:2])


def make_leaf_at(r_tip, theta_deg):
    """Identical snap-off ear to make_leaf(), rooted at (r_tip, theta_deg) in the print pose."""
    saved = tr.B_TIP_R, tr.LEAF_THETA
    tr.B_TIP_R, tr.LEAF_THETA = float(r_tip), float(theta_deg)
    try:
        return tr.make_leaf()
    finally:
        tr.B_TIP_R, tr.LEAF_THETA = saved


# ------------------------------------------------------------- print layout

def layout_extent(V_A, V_B_all, open_deg, step=0.1):
    """Best rigid z-rotation (deg) of the opened pose (B swung to jaw = 180 - open) and its bbox."""
    Bp = rotate_about_hinge(V_B_all, 180.0 - open_deg)
    P = np.vstack([V_A[:, :2], Bp[:, :2]])
    best = None
    for phi in np.arange(0.0, 180.0, step):
        Q = P @ rot_xy(phi).T
        w, h = np.ptp(Q[:, 0]), np.ptp(Q[:, 1])
        if best is None or max(w, h) < best[0]:
            best = (max(w, h), phi, w, h)
    return best


def max_open_angle(V_A, V_B_all, limit):
    lo, hi = 0.0, 90.0
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if layout_extent(V_A, V_B_all, mid, 0.5)[0] <= limit:
            lo = mid
        else:
            hi = mid
    return lo


def extent_clouds(n, jawA, jawB, v38_tooth_leaf):
    """Vertex clouds (A, B+tooth+leaf) of the n-period model, from the unspliced jaws.

    Only the extremes matter for bed fit, and everything beyond the inserted block is a pure
    translation by n * pitch along d (A in print pose moves the other way). Valid for any n >= 0.
    """
    VA, _ = from_manifold(jawA)
    VBm, _ = from_manifold(jawB)
    cut = SEAM_S0 + TOOTH_PITCH

    def moved(V, sign, extra=None):
        V = V.copy()
        s = ((V[:, :2] - H) @ E_D) * sign
        m = s > cut - 1e-9
        V[m, :2] += sign * n * TOOTH_PITCH * E_D
        return V

    # tooth/leaf come from the unmodified v3.8 constants and are rigidly carried with B's end
    tl = v38_tooth_leaf.copy()
    tl[:, :2] += n * TOOTH_PITCH * E_D
    return moved(VA, -1.0), np.vstack([moved(VBm, 1.0), tl])


def v38_tooth_leaf_vertices():
    # call before configure_v38_module(): uses the untouched v3.8 constants
    out = []
    for shape in (tr.make_tooth(), tr.make_leaf()):
        verts, _ = shape.tessellate(0.1)
        out.append(np.array([[v.X, v.Y, v.Z] for v in verts]))
    return np.vstack(out)


def max_n_for_open_angle(open_deg, jawA, jawB, tl, margin=BED_MARGIN_MM, n_max=60):
    """Largest n whose spliced jaws, the solid main exports, fit the bed.

    Not extent_clouds: that rigidly translates the unspliced jaws and the
    v3.8 tooth, which is the wrong model once the jaws are cut and rejoined.
    """
    limit = BED_MM - 2 * margin
    best = 0
    tooth = None if tl is None else np.asarray(tl, float)
    for n in range(0, n_max + 1):
        bl, _nb = splice(jawB, n)
        al_latched, _na = splice(rotate_manifold_about_hinge(jawA, 180.0), n)
        al = rotate_manifold_about_hinge(al_latched, -180.0)
        a, _ = from_manifold(al)
        b, _ = from_manifold(bl)
        if tooth is not None and len(tooth):
            carried = tooth.copy()
            carried[:, :2] += n * TOOTH_PITCH * E_D
            b = np.vstack([b, carried])
        if layout_extent(a, b, open_deg, 0.5)[0] <= limit:
            best = n
        else:
            break
    return best


# --------------------------------------------------------------------- 3MF
def write_printed_3mf(dest: Path, bodies, title, description):
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
         'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
         f' <metadata name="Title">{title}</metadata>',
         f' <metadata name="Description">{description}</metadata>',
         ' <resources>', '  <basematerials id="10">']
    for name, colour, *_ in bodies:
        L.append(f'   <base name="{name}" displaycolor="{colour}"/>')
    L.append('  </basematerials>')
    for i, (name, colour, V, F) in enumerate(bodies, 1):
        L.append(f'  <object id="{i}" p:UUID="0000000{i}-c3c3-4000-8000-0000000000a8" type="model" name="{name}" pid="10" pindex="{i - 1}">')
        L += ['   <mesh>', '    <vertices>']
        L += [f'     <vertex x="{x:.8g}" y="{y:.8g}" z="{z:.8g}"/>' for x, y, z in V]
        L += ['    </vertices>', '    <triangles>']
        L += [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in F]
        L += ['    </triangles>', '   </mesh>', '  </object>']
    L += [' </resources>', ' <build>']
    L += [f'  <item objectid="{i}" p:UUID="0000001{i}-c3c3-4000-8000-0000000000a8" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
          for i in range(1, len(bodies) + 1)]
    L += [' </build>', '</model>', '']
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
          ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
          ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            ' <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w") as z:
        z.writestr("[Content_Types].xml", ct, compress_type=ZIP_DEFLATED)
        z.writestr("_rels/.rels", rels, compress_type=ZIP_DEFLATED)
        z.writestr("3D/3dmodel.model", "\n".join(L), compress_type=ZIP_DEFLATED)
    return dest


# ---------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=None, help=f"inserted tooth periods (default {N_TEETH})")
    ap.add_argument("--target-length", type=float, default=TARGET_LENGTH_MM,
                    help="closed clip length in mm; rounds to the nearest whole period")
    ap.add_argument("--open-angle", type=float, default=OPEN_ANGLE_DEG)
    ap.add_argument("--out", type=Path, default=EXPORT)
    ap.add_argument("--no-step", action="store_true")
    ap.add_argument("--fit-open-angle", type=float, default=None,
                    help="choose the largest N that fits the bed at this opening angle (overrides --n)")
    a = ap.parse_args(argv)

    l0 = v38_closed_length()
    A0, B0 = load_official_jaws()
    tl38 = v38_tooth_leaf_vertices()
    if a.fit_open_angle is not None:
        n = max_n_for_open_angle(a.fit_open_angle, A0, B0, tl38)
        a.open_angle = a.fit_open_angle
        print(f"largest N that fits {BED_MM:.0f} mm bed (margin {BED_MARGIN_MM} mm) at {a.fit_open_angle} deg: {n}")
    else:
        n = a.n if a.n is not None else (n_for_length(a.target_length, l0) if a.target_length else N_TEETH)
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    tag = f"N{n}"
    print(f"N_TEETH = {n}; closed length {length_for_n(n, l0):.2f} mm (v3.8 {l0:.2f}); pitch {TOOTH_PITCH} mm")

    err_b = periodicity_error(B0)[0]
    err_a = periodicity_error(rotate_manifold_about_hinge(A0, 180.0))[0]
    print("periodicity error (mm3 symmetric difference of adjacent periods): "
          f"B {err_b:.3f}, A latched {err_a:.3f}")
    clip_gates.require_periodicity(err_b)
    clip_gates.require_periodicity(err_a)
    Bl, nb = splice(B0, n)
    Al_latched, na = splice(rotate_manifold_about_hinge(A0, 180.0), n)
    clip_gates.require_one_component(nb, na)
    Al = rotate_manifold_about_hinge(Al_latched, -180.0)
    print(f"spliced: B {Bl.volume():.1f} mm3 ({nb} shells before dropping slivers), A {Al.volume():.1f} mm3 ({na})")

    cad = build_cad(n)
    ov, info = derive(n)
    print(json.dumps({k: round(v, 5) if isinstance(v, float) else v for k, v in info.items()}))
    tooth_m, hole_m = shape_to_manifold(cad["tooth"]), shape_to_manifold(cad["hole"])
    leaf_m, front_m = shape_to_manifold(cad["leaf"], 0.005), shape_to_manifold(cad["front"])
    A_cut = Al - hole_m
    B_cut = Bl - front_m
    r_a, th_a = tip_polar(A_cut, sign=-1.0)
    leaf_a = make_leaf_at(r_a, th_a)
    leaf_a_m = shape_to_manifold(leaf_a, 0.005)
    attach = (leaf_a_m ^ A_cut).volume()
    info = dict(info, a_tip_r=r_a, a_leaf_theta=th_a, a_leaf_attach_mm3=attach)
    print(f"A tip leaf: r {r_a:.3f} mm, theta {th_a:.3f} deg; neck ∩ A = {attach:.3f} mm3")
    meshes = {"jawA-with-hole": A_cut, "jawB-front-ramp": B_cut, "tooth": tooth_m, "leaf": leaf_m,
              "leaf-A": leaf_a_m, "hole-cutter": hole_m, "front-ramp-cutter": front_m}
    np_meshes = {}
    for name, M in meshes.items():
        V, F, grid = export_mesh(M)
        np_meshes[name] = (V, F)
        clip_gates.commit_mesh(
            out / f"crocodile-clip-long-{tag}-{name}.stl",
            name, V, F, grid, is_closed(V, F), write_stl,
        )
        print(f"  {name}: V {M.volume():.2f} mm3, {len(F)} tris, status {M.status()}, "
              f"closed after float32 rounding: {is_closed(V, F)} (weld grid {grid})")
    if not a.no_step:
        for name, shape in (("tooth", cad["tooth"]), ("hole", cad["hole"]), ("leaf", cad["leaf"]),
                            ("front", cad["front"]), ("leaf-A", leaf_a)):
            tr.export_part.export_step(shape, str(out / f"crocodile-clip-long-{tag}-{name}.step"))
    bodies = []
    for name, colour, key in (("jaw A", "#C8823CFF", "jawA-with-hole"), ("jaw B", "#4F86C6FF", "jawB-front-ramp"),
                              ("tooth", "#229650FF", "tooth"), ("leaf", "#D4A020FF", "leaf"),
                              ("leaf A", "#D4A020FF", "leaf-A")):
        V, F = np_meshes[key]
        bodies.append((name, colour, V, F))
    write_printed_3mf(out / f"crocodile-clip-long-{tag}-printed.3mf", bodies,
                      f"Crocodile clip long {tag}",
                      f"Open print pose, {n} inserted tooth periods of {TOOTH_PITCH} mm. World frame.")
    # print layout
    stay = [V for name, _, V, _ in bodies if name in ("jaw A", "leaf A")]
    swing = [V for name, _, V, _ in bodies if name not in ("jaw A", "leaf A")]
    VA, VBall = np.vstack(stay), np.vstack(swing)
    ext = layout_extent(VA, VBall, a.open_angle)
    limit = BED_MM - 2 * BED_MARGIN_MM
    angle = a.open_angle if ext[0] <= limit else max_open_angle(VA, VBall, limit)
    ext = layout_extent(VA, VBall, angle)
    print(f"layout: opening {angle:.2f} deg (requested {a.open_angle}); bbox {ext[2]:.1f} x {ext[3]:.1f} mm "
          f"at z-rotation {ext[1]:.1f} deg; bed {BED_MM} margin {BED_MARGIN_MM}")
    # laid-out 3MF: B, tooth and leaf swung to jaw = 180 - angle, then the whole model rotated and
    # centred on the bed (pre-cut meshes, world == bed frame)
    _, phi, w, h = ext
    swung = []
    for name, colour, V, F in bodies:
        V = V.copy()
        if name not in ("jaw A", "leaf A"):
            V = rotate_about_hinge(V, 180.0 - angle)
        swung.append((name, colour, V, F))
    P = np.vstack([V[:, :2] for _, _, V, _ in swung])
    R = rot_xy(phi)
    Q = P @ R.T
    off = np.array([BED_MM / 2, BED_MM / 2]) - 0.5 * (Q.min(0) + Q.max(0))
    placed = []
    for name, colour, V, F in swung:
        V = V.copy()
        V[:, :2] = V[:, :2] @ R.T + off
        placed.append((name, colour, V, F))
    layout_path = write_printed_3mf(out / f"crocodile-clip-long-{tag}-layout-{angle:.1f}deg.3mf", placed,
                                    f"Crocodile clip long {tag} print layout",
                                    f"Jaws opened to {angle:.1f} deg on a {BED_MM:.0f} mm bed, bbox {w:.1f} x {h:.1f} mm.")
    summary = dict(n_teeth=n, pitch_mm=TOOTH_PITCH, closed_length_mm=length_for_n(n, l0), v38_closed_length_mm=l0,
                   seam_s0_mm=SEAM_S0, open_angle_deg=angle, bed_bbox_mm=[w, h], layout_z_rotation_deg=phi,
                   regenerated=dict((k, (float(v))) for k, v in ov.items()), derived={k: float(v) for k, v in info.items()},
                   volumes_mm3={k: float(M.volume()) for k, M in meshes.items()})
    (out / f"crocodile-clip-long-{tag}-summary.json").write_text(json.dumps(summary, indent=2))
    print(f"  Wrote {layout_path}")
    return n, info, ext, angle


if __name__ == "__main__":
    main()
