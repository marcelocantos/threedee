# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Preview PNGs for the two-faced foot: both faces in 3D, sections against
the scan, the model over the scan, and the recommended print (two halves,
one plate each).

Needs trimesh and matplotlib (``~/.py/bin/python``). Run after
``register_scan.py`` and ``dress_dummy_foot.py``. Writes
``export/previews/v4-*.png`` and ``v5-pin-sections.png``.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

import argparse  # noqa: E402

HERE = Path(__file__).resolve().parent
EXP = HERE / "export"
OUT = EXP / "previews"
OUT.mkdir(parents=True, exist_ok=True)

_parser = argparse.ArgumentParser(description=__doc__)
_parser.add_argument("--only", choices=("pin-sections",), default=None)
ONLY = _parser.parse_args().only

model = trimesh.load(EXP / "dress-dummy-foot.stl")
scan = trimesh.load(EXP / "scan-registered.stl")
plates = {k: trimesh.load(EXP / f"dress-dummy-foot-half-{k}-plate.stl") for k in ("top", "bottom")}
fit = json.loads((EXP / "fit.json").read_text())
W0, W1 = fit["web_z_mm"]
MID = (W0 + W1) / 2


def by_height(ax, mesh, cmap):
    tri = mesh.triangles
    order = np.argsort(tri[:, :, 2].mean(1))
    z = tri[order][:, :, 2].mean(1)
    col = plt.get_cmap(cmap)(0.3 + 0.6 * (z - z.min()) / max(np.ptp(z), 1e-9))
    ax.add_collection(PolyCollection(tri[order][:, :, :2], facecolors=col, edgecolors="none"))


def gray(ax, mesh):
    light = np.array([-0.45, -0.55, 0.7]) / np.linalg.norm([-0.45, -0.55, 0.7])
    tri = mesh.triangles
    col = plt.get_cmap("gray")(0.15 + 0.8 * np.clip(mesh.face_normals @ light, 0.05, 1))
    ax.add_collection(PolyCollection(tri[:, :, :2], facecolors=col, edgecolors="none"))


def render(mesh, elev, azim, px=1400, colours=None):
    a, e = np.radians(azim), np.radians(elev)
    rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
    rot = rx @ rz
    v = (mesh.vertices - mesh.centroid) @ rot.T
    nrm = mesh.face_normals @ rot.T
    lo, hi = v[:, :2].min(0), v[:, :2].max(0)
    scale = (px - 40) / np.ptp(v[:, 0])
    w, h = px, int(np.ptp(v[:, 1]) * scale) + 40
    xy = (v[:, :2] - lo) * scale + 20
    zb = np.full((h, w), -np.inf)
    img = np.ones((h, w, 3))
    light = np.array([-0.3, 0.5, 0.8]) / np.linalg.norm([-0.3, 0.5, 0.8])
    colours = np.tile([0.18, 0.62, 0.32], (len(mesh.faces), 1)) if colours is None else colours
    for f, nn, base in zip(mesh.faces, nrm, colours):
        if nn[2] <= 0:
            continue
        p = xy[f]
        z = v[f, 2]
        x0, y0 = np.floor(p.min(0)).astype(int)
        x1, y1 = np.ceil(p.max(0)).astype(int)
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(d) < 1e-12:
            continue
        l0 = ((p[1, 1] - p[2, 1]) * (gx - p[2, 0]) + (p[2, 0] - p[1, 0]) * (gy - p[2, 1])) / d
        l1 = ((p[2, 1] - p[0, 1]) * (gx - p[2, 0]) + (p[0, 0] - p[2, 0]) * (gy - p[2, 1])) / d
        l2 = 1 - l0 - l1
        m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        zz = l0 * z[0] + l1 * z[1] + l2 * z[2]
        gx, gy, zz = gx[m], gy[m], zz[m]
        ok = (gx >= 0) & (gx < w) & (gy >= 0) & (gy < h)
        gx, gy, zz = gx[ok], gy[ok], zz[ok]
        better = zz > zb[gy, gx]
        gx, gy, zz = gx[better], gy[better], zz[better]
        zb[gy, gx] = zz
        img[gy, gx] = base * (0.35 + 0.65 * max(nn @ light, 0)) + 0.12
    return np.clip(img[::-1], 0, 1)



if ONLY is None:
    # 1. Both faces.
    under = model.copy()
    under.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    fig, axs = plt.subplots(2, 1, figsize=(14, 12))
    axs[0].imshow(render(model, -50, 20))
    axs[0].set_title("Top face (scanned): Warren truss ribs, 3.1 mm deep")
    axs[1].imshow(render(under, -50, 20))
    axs[1].set_title("Underside (turned over about X): the top face mirrored through the mid-plane (Marcelo: symmetrical)")
    for ax in axs:
        ax.set_axis_off()
    plt.tight_layout()
    plt.savefig(OUT / "v4-01-faces-3d.png", dpi=100)
    plt.close()

    # 2. Sections against the scan's top surface.
    sp = trimesh.sample.sample_surface_even(scan, 500000, seed=2)[0]
    fig, axs = plt.subplots(4, 1, figsize=(15, 15))
    for ax, (axis, val, lim) in zip(axs, [("x", 40.0, (-6, 62)), ("x", 140.0, (-6, 44)), ("y", 20.0, (-3, 136)), ("y", 20.0, (132, 270))]):
        normal = [1, 0, 0] if axis == "x" else [0, 1, 0]
        origin = [val, 0, 0] if axis == "x" else [0, val, 0]
        coord = 1 if axis == "x" else 0
        sec = model.section(plane_origin=origin, plane_normal=normal)
        if sec is not None:
            for d in sec.discrete:
                ax.fill(d[:, coord], d[:, 2], color="tab:orange", alpha=0.55, lw=0.8, ec="tab:red")
        near = np.abs(sp[:, 0 if axis == "x" else 1] - val) < 0.3
        ax.scatter(sp[near, coord], sp[near, 2], s=1.2, c="k", label="scan (top face only)")
        ax.axhline(MID, color="tab:blue", ls="--", lw=0.8, label=f"split plane z={MID:g}")
        ax.axhspan(W0, W1, color="tab:blue", alpha=0.06, label=f"web {W1 - W0:.1f} mm")
        ax.set_xlim(*lim)
        ax.set_ylim(-1, 12)
        ax.set_aspect("equal")
        ax.grid(True, lw=0.3)
        ax.set_title(f"Section at {axis.upper()} = {val:g} mm (orange = model, dots = scan)", fontsize=10)
        ax.set_xlabel(("Y" if axis == "x" else "X") + " (mm)")
        ax.set_ylabel("Z (mm)")
        ax.legend(loc="upper right", fontsize=7)
    plt.tight_layout()
    plt.savefig(OUT / "v4-02-sections.png", dpi=110)
    plt.close()

    # 3. Model over the scan (plan).
    fig, ax = plt.subplots(figsize=(15, 6))
    gray(ax, scan)
    for z, col, lab in [(W0 + 0.5, "tab:blue", "outline"), (W1 + 2.0, "tab:red", "top walls + ribs"), (1.5, "tab:green", "underside walls + ribs (mirror of top)")]:
        sec = model.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        for i, p in enumerate([] if sec is None else sec.discrete):
            ax.plot(p[:, 0], p[:, 1], color=col, lw=0.8, label=lab if i == 0 else None)
    ax.set_aspect("equal")
    ax.set_xlim(-6, 274)
    ax.set_ylim(-8, 96)
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Model section lines over the registered scan (top view)")
    plt.tight_layout()
    plt.savefig(OUT / "v4-03-model-vs-scan.png", dpi=110)
    plt.close()

    # 4. Recommended print: two halves, cut face down, one plate each.
    S = 256.0
    m = (S - fit["usable_square_mm"]) / 2
    fig, axs = plt.subplots(1, 2, figsize=(16, 8.6))
    for ax, k in zip(axs, ("top", "bottom")):
        ax.add_patch(Rectangle((0, 0), S, S, fc="#d9d4cc", ec="k", lw=1.5))
        ax.add_patch(Rectangle((m, m), S - 2 * m, S - 2 * m, fill=False, ec="0.4", ls="--", lw=1))
        by_height(ax, plates[k], "Greens")
        ax.set_xlim(-8, S + 8)
        ax.set_ylim(-8, S + 8)
        ax.set_aspect("equal")
        ax.set_title(f"Plate {1 if k == 'top' else 2}: {k} half, cut face down, ribs up\n"
                     f"~{fit['half_' + k + '_mass_g']:g} g, 5.2 mm tall, no supports", fontsize=10)
    fig.suptitle(f"X1C 256 mm bed, {m:g} mm keep-out (dashed). Each half needs a {fit['single_part_square_mm']:g} mm square "
                 f"at {fit['single_part_diagonal_angle_deg']:g} deg, so one half per plate. "
                 f"{fit['pins']} pin holes, {fit['pin_length_mm']:g} mm lengths of 1.75 mm filament.", fontsize=10)
    plt.tight_layout()
    plt.savefig(OUT / "v4-04-bed-halves.png", dpi=100)
    plt.close()

    # 5. The halves in 3D, cut faces showing the pin holes.
    ht = trimesh.load(EXP / "dress-dummy-foot-half-top.stl")
    ht.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    fig, ax = plt.subplots(figsize=(14, 6))
    ax.imshow(render(ht, -50, 20))
    ax.set_axis_off()
    ax.set_title("Top half's cut face (glue face): web mid-plane with the pin holes")
    plt.tight_layout()
    plt.savefig(OUT / "v4-05-glue-face.png", dpi=100)
    plt.close()


# ---------------------------------------------------------------------------
# v3: alignment pins.
# ---------------------------------------------------------------------------
HT = trimesh.load(EXP / "dress-dummy-foot-half-top-assembled.stl")
HB = trimesh.load(EXP / "dress-dummy-foot-half-bottom-assembled.stl")
PINS = trimesh.load(EXP / "dress-dummy-foot-pins-assembled.stl")
PP = fit["pin_positions"]
GREEN, BLUE, ORANGE = [0.18, 0.62, 0.32], [0.22, 0.42, 0.75], [0.95, 0.5, 0.1]


def combo(parts):
    meshes = [m for m, _ in parts]
    cols = np.vstack([np.tile(c, (len(m.faces), 1)) for m, c in parts])
    return trimesh.util.concatenate(meshes), cols


# 1. Exploded assembly.
lift_pins, lift_top = 9.0, 22.0
pins_up = PINS.copy(); pins_up.apply_translation([0, 0, lift_pins])
top_up = HT.copy(); top_up.apply_translation([0, 0, lift_top])
fig, axs = plt.subplots(2, 1, figsize=(15, 13))
for ax, (el, az, t) in zip(axs, [(-58, 20, "from the mounting-edge side"), (-58, 200, "from the top-edge side")]):
    m, c = combo([(HB, GREEN), (pins_up, ORANGE), (top_up, BLUE)])
    ax.imshow(render(m, el, az, px=1500, colours=c))
    ax.set_axis_off()
    ax.set_title(f"Exploded, {t}: bottom half (green), 10 filament pins (orange), top half (blue)", fontsize=11)
plt.tight_layout()
plt.savefig(OUT / "v4-06-assembly-exploded.png", dpi=100)
plt.close()

# 1b. Bottom half's glue face with pins pressed in (what you see before closing it).
hb_up = HB.copy(); hb_up.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
pins_in = PINS.copy(); pins_in.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
m, c = combo([(hb_up, GREEN), (pins_in, ORANGE)])
fig, ax = plt.subplots(figsize=(15, 6.5))
ax.imshow(render(m, -50, 20, px=1500, colours=c))
ax.set_axis_off()
ax.set_title("Bottom half, glue face up, pins pressed into its sockets (3.8 mm stands proud)")
plt.tight_layout()
plt.savefig(OUT / "v4-07-pins-in-bottom-half.png", dpi=100)
plt.close()

# 2. Sections through pins.
cases = [("mounting edge 2", "x"), ("top wall", "x"), ("toe tab", "x"), ("tall end, bottom post", "x"), ("slanted wall", "x"), ("top corner", "x")]
fig, axs = plt.subplots(4, 2, figsize=(15, 15), gridspec_kw={"height_ratios": [1, 1, 1, 1.1]})
flat = axs[:3].ravel()
for ax, (name, axis) in zip(flat, cases):
    x, y = PP[name]
    for mesh, col in [(HB, "tab:green"), (HT, "tab:blue"), (PINS, "tab:orange")]:
        sec = mesh.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
        for d in ([] if sec is None else sec.discrete):
            ax.fill(d[:, 1], d[:, 2], color=col, alpha=0.7, lw=0.5, ec="k")
    ax.axhline(MID, color="k", ls=":", lw=0.7)
    ax.set_xlim(y - 7, y + 7)
    ax.set_ylim(-0.5, 10.9)
    ax.set_aspect("equal")
    ax.grid(True, lw=0.3)
    ax.set_title(f"{name}: section at X = {x:g}", fontsize=10)
    ax.set_xlabel("Y (mm)")
    ax.set_ylabel("Z (mm)")
gs = axs[3, 0].get_gridspec()
for a in axs[3]:
    a.remove()
ax = fig.add_subplot(gs[3, :])
y = PP["mounting edge 2"][1]
for mesh, col in [(HB, "tab:green"), (HT, "tab:blue"), (PINS, "tab:orange")]:
    sec = mesh.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    for d in ([] if sec is None else sec.discrete):
        ax.fill(d[:, 0], d[:, 2], color=col, alpha=0.7, lw=0.4, ec="k")
ax.axhline(MID, color="k", ls=":", lw=0.7)
ax.set_xlim(55, 200)
ax.set_ylim(-0.5, 10.9)
ax.set_aspect("equal")
ax.grid(True, lw=0.3)
ax.set_title(f"Along the mounting-edge wall, Y = {y:g}: three pins (X 68, 121, 185.5)", fontsize=10)
sock = fit["socket_hole_mm"]["diameter"]
loc = fit["locate_hole_mm"]["diameter"]
fig.suptitle(
    f"Green = bottom half ({sock:.2f} mm holes), blue = top half ({loc:.2f} mm holes), "
    f"orange = 1.75 mm filament pin, {fit['pin_length_mm']:g} mm long. "
    f"Both are a snug press fit. Holes {fit['socket_hole_mm']['depth']:g} mm deep each side, "
    f"0.4 mm lead-in. Dotted = split plane.",
    fontsize=10,
)
plt.tight_layout()
for name in ("v4-08-pin-sections.png", "v5-pin-sections.png"):
    plt.savefig(OUT / name, dpi=100)
plt.close()

if ONLY is None:
    # 3. Print plates with the pin holes marked.
    S = 256.0
    m = (S - fit["usable_square_mm"]) / 2
    fig, axs = plt.subplots(1, 2, figsize=(16, 8.8))
    for ax, k in zip(axs, ("top", "bottom")):
        ax.add_patch(Rectangle((0, 0), S, S, fc="#d9d4cc", ec="k", lw=1.5))
        ax.add_patch(Rectangle((m, m), S - 2 * m, S - 2 * m, fill=False, ec="0.4", ls="--", lw=1))
        by_height(ax, plates[k], "Greens" if k == "bottom" else "Blues")
        sec = plates[k].section(plane_origin=[0, 0, 1.0], plane_normal=[0, 0, 1])
        for d in ([] if sec is None else sec.discrete):
            if np.ptp(d[:, 0]) < 4 and np.ptp(d[:, 1]) < 4:
                ax.plot(d[:, 0], d[:, 1], color="tab:red", lw=1.5)
                ax.add_patch(plt.Circle(d[:, :2].mean(0), 4, fill=False, ec="tab:red", lw=1))
        ax.set_xlim(-8, S + 8)
        ax.set_ylim(-8, S + 8)
        ax.set_aspect("equal")
        hole = fit["locate_hole_mm" if k == "top" else "socket_hole_mm"]
        ax.set_title(f"Plate {1 if k == 'top' else 2}: {k} half, cut face down, no supports, ~{fit['half_' + k + '_mass_g']:g} g\n"
                     f"10 x {hole['diameter']:g} mm holes {hole['depth']:g} deep (circled red)", fontsize=10)
    fig.suptitle(f"X1C 256 mm bed, {m:g} mm keep-out (dashed). Each half turned {fit['single_part_diagonal_angle_deg']:g} deg needs "
                 f"{fit['single_part_square_mm']:g} of {fit['usable_square_mm']:g} mm: fits, one half per plate.", fontsize=11)
    plt.tight_layout()
    plt.savefig(OUT / "v4-09-print-plates.png", dpi=100)
    plt.close()

    # 4. Pin layout (plan).
    fig, ax = plt.subplots(figsize=(16, 6.5))
    for z, col in [(MID - 0.1, "0.3"), (MID + 2.5, "tab:blue")]:
        sec = (HB if z < MID else HT).section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        for d in ([] if sec is None else sec.discrete):
            ax.plot(d[:, 0], d[:, 1], color=col, lw=0.6)
    for i, (k, (x, y)) in enumerate(PP.items(), 1):
        ax.add_patch(plt.Circle((x, y), 2.5, color="tab:orange", alpha=0.9))
        ax.annotate(f"{i}. {k}\n({x:g}, {y:g})", (x, y), xytext=(x + 3, y + (6 if y < 40 else -9)), fontsize=7)
    ax.set_aspect("equal")
    ax.set_xlim(-6, 274)
    ax.set_ylim(-8, 96)
    ax.grid(True, lw=0.3)
    ax.set_title("Pin layout (top view, part frame, mm). Asymmetric: the halves only mate one way.", fontsize=11)
    plt.tight_layout()
    plt.savefig(OUT / "v4-10-pin-layout.png", dpi=100)
    plt.close()

print("\n".join(str(p) for p in sorted(list(OUT.glob("v4-*.png")) + list(OUT.glob("v5-*.png")))))
