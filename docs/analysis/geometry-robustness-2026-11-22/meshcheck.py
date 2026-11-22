# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Independent validator for exported parts (analysis tool, not product code).

Two layers, both independent of the part scripts:

* BREP: solid count, BRepCheck validity, closed shells, self-interference
  (BOPAlgo_ArgumentAnalyzer), pairwise overlap of the solids in a compound.
* Mesh, from the binary STL that build123d writes: vertices welded on exact
  float32 coordinates, then edge manifoldness (every undirected edge used by
  exactly two triangles, once in each direction), degenerate triangles,
  signed volume, connected components, and normal-ray thickness / gap
  sampling (from area-weighted random surface points, a ray along the inward
  normal to the first other surface hit is the local wall thickness; along
  the outward normal, the local air gap to the part's own surface).

Usage as a library: ``check(shape, seed=..., samples=...) -> dict``.
"""

from __future__ import annotations

import math
import struct
import tempfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import build123d
from OCP.BRepAlgoAPI import BRepAlgoAPI_Check
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRep import BRep_Tool
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


# ----------------------------------------------------------------- BREP layer


def brep_report(shape, overlap_check=True):
    solids = list(shape.solids())
    out = {
        "solids": len(solids),
        "valid": bool(BRepCheck_Analyzer(shape.wrapped).IsValid()),
        "volume": float(shape.volume),
        "solid_volumes": [float(s.volume) for s in solids],
    }
    open_shells = 0
    exp = TopExp_Explorer(shape.wrapped, TopAbs_SHELL)
    while exp.More():
        if not BRep_Tool.IsClosed_s(TopoDS.Shell(exp.Current())):
            open_shells += 1
        exp.Next()
    out["open_shells"] = open_shells
    # Self-interference of each solid (faces of one solid crossing each other),
    # plus small-edge checks: BRepAlgoAPI_Check(shape, test_SE, test_SI).
    selfx = 0
    for s in solids:
        if not BRepAlgoAPI_Check(s.wrapped, True, True).IsValid():
            selfx += 1
    out["self_interfering_solids"] = selfx
    # Pairwise overlap of separate solids (a compound of printed parts that
    # silently interpenetrate is two bodies the slicer will union).
    overlaps = []
    if overlap_check and 1 < len(solids) <= 60:
        boxes = [s.bounding_box() for s in solids]
        for i in range(len(solids)):
            for j in range(i + 1, len(solids)):
                bi, bj = boxes[i], boxes[j]
                if (bi.min.X > bj.max.X or bj.min.X > bi.max.X or bi.min.Y > bj.max.Y
                        or bj.min.Y > bi.max.Y or bi.min.Z > bj.max.Z or bj.min.Z > bi.max.Z):
                    continue
                common = solids[i] & solids[j]
                v = sum(c.volume for c in common.solids()) if common is not None else 0.0
                if v > 1e-6:
                    overlaps.append((i, j, v))
    out["overlapping_pairs"] = overlaps
    return out


# ----------------------------------------------------------------- mesh layer


def read_stl(path):
    data = Path(path).read_bytes()
    (n,) = struct.unpack_from("<I", data, 80)
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                        count=n, offset=84)
    tri = rec["v"].reshape(-1, 3)
    verts, inv = np.unique(tri, axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    return verts.astype(np.float64), faces


def mesh_from_shape(shape, tolerance=1e-3, angular_tolerance=0.1):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "m.stl"
        build123d.export_stl(shape, str(p), tolerance=tolerance, angular_tolerance=angular_tolerance)
        return read_stl(p)


def mesh_report(V, F):
    out = {"triangles": int(len(F)), "vertices": int(len(V))}
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cross = np.cross(b - a, c - a)
    area2 = np.linalg.norm(cross, axis=1)
    out["degenerate_triangles"] = int(np.sum(area2 < 1e-12))
    collapsed = (F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2])
    out["collapsed_triangles"] = int(collapsed.sum())
    out["signed_volume"] = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)
    out["area"] = float(area2.sum() / 2)
    good = ~collapsed
    Fg = F[good]
    directed = np.concatenate([Fg[:, [0, 1]], Fg[:, [1, 2]], Fg[:, [2, 0]]])
    und = np.sort(directed, axis=1)
    key = und[:, 0].astype(np.int64) * (len(V) + 1) + und[:, 1]
    uniq, counts = np.unique(key, return_counts=True)
    out["boundary_edges"] = int(np.sum(counts == 1))
    out["nonmanifold_edges"] = int(np.sum(counts > 2))
    dkey = directed[:, 0].astype(np.int64) * (len(V) + 1) + directed[:, 1]
    _, dcounts = np.unique(dkey, return_counts=True)
    out["misoriented_edges"] = int(np.sum(dcounts > 1))
    # Connected components over shared vertices.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = coo_matrix((np.ones(len(directed)), (directed[:, 0], directed[:, 1])), shape=(len(V), len(V)))
    ncomp, labels = connected_components(m, directed=False)
    used = np.unique(Fg)
    out["components"] = int(len(np.unique(labels[used])))
    E = len(uniq)
    out["euler"] = int(len(used) - E + len(Fg))
    return out


def _ray_hits(orig, d, tris, tmax):
    """Möller–Trumbore against candidate triangles (k,3,3); smallest t > 0."""
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    e1, e2 = v1 - v0, v2 - v0
    p = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, p)
    ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = orig - v0
    u = np.einsum("ij,ij->i", s, p) * inv
    q = np.cross(s, e1)
    v = (q @ d) * inv
    t = np.einsum("ij,ij->i", e2, q) * inv
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-7) & (t <= tmax)
    if not hit.any():
        return math.inf, 1.0
    k = np.nonzero(hit)[0][np.argmin(t[hit])]
    n = np.cross(e1[k], e2[k])
    n = n / (np.linalg.norm(n) or 1.0)
    return float(t[k]), float(n @ d)


GRAZING = 0.5  # cos 60 degrees


def thickness_samples(V, F, samples=4000, seed=0, tmax=3.0):
    """Normal-ray wall thickness and air gap at area-weighted random points.

    Returns arrays (points, normals, thickness, gap); inf means > tmax.
    """
    rng = np.random.default_rng(seed)
    T = V[F]
    cross = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area = np.linalg.norm(cross, axis=1)
    keep = area > 1e-12
    T, cross, area = T[keep], cross[keep], area[keep]
    N = cross / area[:, None]
    cent = T.mean(axis=1)
    rad = np.linalg.norm(T - cent[:, None, :], axis=2).max(axis=1)
    big = rad > tmax
    small_idx = np.nonzero(~big)[0]
    big_idx = np.nonzero(big)[0]
    tree = cKDTree(cent[small_idx]) if len(small_idx) else None
    rmax_small = float(rad[small_idx].max()) if len(small_idx) else 0.0
    pick = rng.choice(len(T), size=samples, p=area / area.sum())
    r1, r2 = rng.random(samples), rng.random(samples)
    s1 = np.sqrt(r1)
    bary = np.stack([1 - s1, s1 * (1 - r2), s1 * r2], axis=1)
    pts = np.einsum("ij,ijk->ik", bary, T[pick])
    nrm = N[pick]
    thick = np.full(samples, math.inf)
    gap = np.full(samples, math.inf)
    for k in range(samples):
        for sign, outarr in ((-1.0, thick), (1.0, gap)):
            d = sign * nrm[k]
            mid = pts[k] + d * (tmax / 2)
            cand = []
            if tree is not None:
                cand = [small_idx[i] for i in tree.query_ball_point(mid, tmax / 2 + rmax_small)]
            idx = np.array(cand + list(big_idx), dtype=np.int64)
            idx = idx[idx != pick[k]]
            if len(idx):
                t, cos = _ray_hits(pts[k], d, T[idx], tmax)
                # The nearest hit must face the ray (exit through a far wall
                # for thickness, enter a facing wall for gaps) within 60
                # degrees; a grazing first hit is the neighbouring face of a
                # 60-90 degree edge, not a wall, and the sample is dropped.
                if math.isfinite(t) and abs(cos) < GRAZING:
                    outarr[k] = math.nan
                else:
                    outarr[k] = t
    return pts, nrm, thick, gap


def check(shape, seed=0, samples=3000, tolerance=1e-3, tmax=3.0, overlap_check=True):
    out = {"brep": brep_report(shape, overlap_check=overlap_check)}
    V, F = mesh_from_shape(shape, tolerance=tolerance)
    out["mesh"] = mesh_report(V, F)
    if samples:
        pts, nrm, thick, gap = thickness_samples(V, F, samples=samples, seed=seed, tmax=tmax)
        thick_f = np.where(np.isnan(thick), np.inf, thick)
        gap_f = np.where(np.isnan(gap), np.inf, gap)
        i = int(np.argmin(thick_f))
        j = int(np.argmin(gap_f))
        thick, gap = thick_f, gap_f
        out["thickness"] = {
            "min": float(thick[i]), "at": pts[i].round(3).tolist(),
            "p01": float(np.percentile(thick, 1)),
            "dropped_grazing": int(np.isinf(thick).sum()),
            "frac_below_0_8": float(np.mean(thick < 0.8)),
            "frac_below_0_4": float(np.mean(thick < 0.4)),
        }
        out["gap"] = {"min": float(gap[j]), "at": pts[j].round(3).tolist()}
    return out


def problems(rep, expect_solids=None, min_wall=None):
    """List of human-readable invariant violations in a check() report."""
    p = []
    b, m = rep["brep"], rep["mesh"]
    if not b["valid"]:
        p.append("BRepCheck invalid")
    if b["open_shells"]:
        p.append(f"{b['open_shells']} open shell(s)")
    if b["self_interfering_solids"]:
        p.append(f"{b['self_interfering_solids']} self-interfering solid(s)")
    if b["overlapping_pairs"]:
        p.append(f"overlapping solids {b['overlapping_pairs'][:4]}")
    if expect_solids is not None and b["solids"] != expect_solids:
        p.append(f"{b['solids']} solids, expected {expect_solids}")
    if any(v <= 0 for v in b["solid_volumes"]):
        p.append("solid with non-positive volume")
    if m["boundary_edges"]:
        p.append(f"{m['boundary_edges']} boundary edges")
    if m["nonmanifold_edges"]:
        p.append(f"{m['nonmanifold_edges']} non-manifold edges")
    if m["misoriented_edges"]:
        p.append(f"{m['misoriented_edges']} misoriented edges")
    if m["signed_volume"] <= 0:
        p.append(f"mesh signed volume {m['signed_volume']:.3f}")
    elif b["volume"] > 0 and abs(m["signed_volume"] - b["volume"]) > 0.01 * b["volume"]:
        p.append(f"mesh volume {m['signed_volume']:.2f} vs BREP {b['volume']:.2f}")
    if expect_solids is not None and m["components"] != expect_solids:
        p.append(f"{m['components']} mesh components, expected {expect_solids}")
    if min_wall is not None and "thickness" in rep and rep["thickness"]["min"] < min_wall:
        p.append(f"wall {rep['thickness']['min']:.3f} mm at {rep['thickness']['at']}")
    return p
