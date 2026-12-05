# Crazy Crocodile Clip

Print-in-place snack-bag clip by [NEWSTREAM](https://makerworld.com/en/@newstream),
downloaded from MakerWorld for a personal print on the Bambu X1 Carbon.

- Model: [The Crazy Crocodile Clip](https://makerworld.com/en/models/1161151-the-crazy-crocodile-clip)
- Source profile: **X2D / enclosed printer profile - solves stuck hinges**
  (profile 920743525, by B3r3av3d on the same model). Chosen because the X1C
  is also an enclosed printer.
- Featured in [I Tested the Most Downloaded 3D Printed Tech!](https://www.youtube.com/watch?v=Yg2t5w8vj5Q)
  by Mrwhosetheboss (from 5:24).
- Licence: **Standard Digital File License**. Personal printing only. Do not
  share, host, remix, or sell the digital files or printed copies.

The official 3MF, every X1C slice, and the derived meshes live in `export/`
(gitignored). Do not commit them, and do not push this model.

How this repo prints, and how design review works, are in
[AGENTS.md](../../AGENTS.md), [docs/printing.md](../../docs/printing.md),
and [docs/orthograph.md](../../docs/orthograph.md).

## Status

- **v3.8** is the finished standard clip. It was printed on the X1 Carbon
  in Bambu PLA Basic green `#00AE42`, AMS tray 0. Marcelo called the
  print perfect. `thumb_release.py` and the official jaw mesh
  (`object_12` in `CrazyCrocodileClip_X2D.3mf`) must not be changed as
  part of later work. The official mesh stays byte-identical; tooth,
  hole, leaf, and front ramp are normal or negative parts.
- **Long N=29** (`crocodile_clip_long.py`, default opening 15°) has been
  generated, reviewed in Orthograph, previewed, and sliced for the X1C
  (`export/crocodile-clip-long-n29-x1c.gcode.3mf`).
  `send.py --check --ams-tray 0` passed. The print has **not** been
  started. Do not send it without an explicit yes. Do not modify v3.8
  in order to make the long clip.

## How to build

From the repo root:

```sh
# v3.8 tooth, hole, leaf, ramp, and assembled 3MF (Makefile stamp)
make projects/crocodile-clip/export/.stamp

# Long variant (v3.8 is imported, not edited)
uv run --frozen --offline python projects/crocodile-clip/crocodile_clip_long.py
uv run --frozen --offline python projects/crocodile-clip/crocodile_clip_long.py \
    --n 29 --open-angle 15
```

Useful long-clip flags: `--n` (default 29), `--target-length` (closed
length in mm, rounded to a whole period), `--open-angle` (default 15),
`--fit-open-angle` (largest `N` that fits the 256 mm bed at that
opening), `--out`, `--no-step`. The stamp is on `make all`. It depends on
`thumb_release.py` only and does not build the long variant. `make clean`
removes `projects/crocodile-clip/export` and
`projects/dress-dummy-foot/export`.

## Geometry that does not change

True pin centre, after the official component and build transforms:

- `H = (125.29273, 130.52351)`
- `V_B = (-0.74122041, 0.67126173)`
- `N_B = (-0.67126173, -0.74122041)`

Jaw value 0 is the flat print pose (jaws collinear); 180 is closed and
latched. Opening angle is `180 − jaw`. A rigid +180° rotation of jaw B
about +Z interleaves the teeth and seats B's end lobe in A's hook. An
earlier point at (125.631, 133.982) was 3.47 mm off the pin; do not use
it.

Jaws are exact prisms along `d` at `α = atan(0.03780) = 2.1647°` from
`V_B`. Tooth pitch is 6.7560 mm along `d` (6.7512 mm along `V_B`); A
teeth sit half a pitch from B.

## Official model and first X1C slice

- `export/CrazyCrocodileClip_X2D.3mf` — Official download, still targeted
  at the Bambu Lab X2D 0.4 mm nozzle. One plate, one object
  (`CrocPlast_02.stl`, `object_12`, sha256 `26c5c5f309e7ee2f…`) plus a
  100% infill cylinder modifier on the hinge. Print-in-place; no
  supports. Designer filament is Bambu PLA Basic, colour `#EC008C`, with
  a leftover unused TPU preset that was not sliced.
- `export/crocodile-clip-x1c.gcode.3mf` — First retarget to the X1 Carbon
  with Bambu Studio 02.09.01.70 (24 November 2026, Melbourne time). This
  was the unmodified official clip, sliced with the designer settings
  below, filament colour then recorded as `#FFFFFF`. Later printed work
  used green `#00AE42`. Treat this slice as historical.

## Designer settings (still the clip profile)

The source process is `0.16mm High Quality @BBL X2D - Better Z-Axis Hinges`
with filament `Bambu PLA Basic @BBL X2D 0.4 nozzle - Full Cooling`. On the
X1C this is `0.16mm High Quality @BBL X1C` **plus the same designer
overrides**. Stock High Quality is not sufficient (it is 2 classic walls,
15% gyroid, ironing off, and so on). See
[docs/printing.md](../../docs/printing.md).

| Setting | Value |
| --- | --- |
| Layer height | 0.16 mm (first layer 0.2 mm) |
| Walls | 3, Arachne, outer / inner 0.42 / 0.45 mm |
| Infill | 20% zig-zag, plus the 100% hinge modifier |
| Supports | Off |
| Ironing | Top surfaces |
| Arc fitting | Off |
| Precise Z height | On |
| Bridge flow | 0.9 |
| Nozzle | 200 °C (initial layer 200 °C) |
| Cooling | Part/aux fan 100% from layer 5; exhaust 70% |
| Bed | Textured PEI, 55 °C |
| Elephant foot | 0.15 mm |
| Brim | `no_brim` from v3 onward (v2 used a 5 mm outer brim) |
| Prime tower | Off |
| Orientation | Unchanged from the official 3MF (flat, 12 mm tall) for v3.8; long N=29 is laid out at 15° opening |

The hinge modifier is a Bambu Generic-Cylinder primitive (radius about
8.378 mm, z 0–12), not a stored mesh.

## Thumb-release versions

A thumb tab hangs from the underside of jaw B's big distal end lobe,
through a new hole in jaw A. The tooth is an **arc segment centred on
the hinge**, so it slides along its own path as the jaws open. Pushing
the tab in the hinge-open direction levers the top jaw out of the snap
catch. From v3 the all-round brim is replaced by a snap-off leaf on B's
distal tip (8 mm disk, 0.36 mm thick, 1.6 mm × 2.5 mm neck).

Current CAD is `thumb_release.py` (v3.8). Intermediate STLs, printed
3MFs, slices, and previews remain under `export/` and
`export/v3.x-previews/`.

| Version | What changed | Print |
| --- | --- | --- |
| v2 | First hinge-centred tooth and hole, 2.5 mm protrusion, 0.3 mm clearance, 5 mm outer brim | Printed 26 November 2026 (Melbourne), green tray 0, came out as intended |
| v3 | 2 mm fatter root toward the hinge, 4.5 mm protrusion, 10% linear Z taper, snap-off leaf, `no_brim` | Not printed |
| v3.1 | Linear taper replaced by a cubic Hermite fitted to redrawn edge-on strokes on the v2 space | Not printed |
| v3.2 | Concave flare from the full 12 mm jaw height at B's lobe face, hole clamped to leave 2 mm skin | Not recorded as printed |
| v3.3 | Flare scaled so the root is 8.00 mm (z = 2–10), tip still 4.22 mm; hole follows, ~2 mm skin | Printed (v3.4 is described as "the printed v3.3 tooth"); leaf proven here |
| v3.4 | `CLEARANCE` 0.5 mm per side; quarter-circle on the free end (the wrong face, in hindsight) | Not recorded as printed |
| v3.5 | Quarter-circle moved onto the catch-facing outer-bottom; 1 mm tip fillet restored | Not recorded as printed |
| v3.6 | Plan-view nose, `NOSE_RADIUS` 3.72 mm from an orange Orthograph arc; v3.3 section, 0.5 mm clearance | Printed and latched; root clearance ended up 0.30 mm once the hole was clamped to a 1.7 mm floor |
| v3.7 | Flanks grown 2.00 mm in Z (hole broke out of A); front-face ramp on B from stroke `01M8DAN58K983XP2Z80S9P9K0H`; leaf moved to the uncut apex | Not recorded as printed |
| v3.8 | Flank growth reduced to 0.83 mm so A's hole keeps a two-perimeter skin (`HOLE_SKIN_MIN = 0.87 mm`); 0.30 mm root clearance kept; ramp and leaf retained | Printed on the X1C, approved as perfect |

v3.8 root is z = 1.17–10.83; the tip grows from 4.22 to 5.88 mm. The
conforming hole is +0.5 mm per side, then clamped to `HOLE_SKIN_MIN` at
the root only. The ramp is a Z-extruded negative part, so `object_12`
stays byte-identical.

v3.8 slice: `export/crocodile-clip-v3.8-x1c.gcode.3mf`, green `#00AE42`,
tray 0, `brim_type=no_brim`. Model about 1 h 3 m 16 s, total about
1 h 11 m 55 s, 14.89 g. Plate gcode contains a real `M620 S0A`.

Bodies for Orthograph and inspection: `export/crocodile-clip-v3.8-printed.3mf`
and `export/v3.8-previews/`.

## Long variant (N=29)

`crocodile_clip_long.py` stretches v3.8 by splicing extra tooth periods.
v3.8 is imported and not edited. Defaults: `N_TEETH = 29`,
`OPEN_ANGLE_DEG = 15.0`.

Both jaws are cut by planes perpendicular to `d` at `s = 68.0 mm` and
`s + pitch` (between the logo text, which ends at about 61.5 mm, and the
thumb-release lobe, which starts at about 83.5 mm). `N + 1` copies of
that slab are fused with `SEAM_OVERLAP = 0.30 mm` (`manifold3d.Mesh64`,
then `set_tolerance(0.01)` and `simplify`, largest component kept), and
the distal part is moved `N * pitch` along `d`. That shift also moves
sideways by `N * pitch * sin(α)` (about 7.4 mm at N=29).

The tooth, hole, front ramp, and B leaf are regenerated at
`R' = R + ρ` with angles remapped so lateral lengths stay the same
(`ρ ≈ 195.92 mm` at N=29, `k ≈ 0.300`). Translating the v3.8 tooth
without retargeting the arc would be wrong. An identical snap-off leaf
is also placed at jaw A's far tip (print-pose rounded outer corner of
the hook end face, not the hook lip): `r = 286.857 mm`,
`θ = −177.369°`.

N=29 at 15° opening fits the 256 mm bed (bounding box 243.5 × 243.4 mm,
about 6.25 mm margin). At 30° it overflows (~260.8 mm). The largest `N`
that fits at 30° with a 4 mm margin is 26. Marcelo chose 15°. At jaw
165° (15° opening) solid intersections are 0 and the minimum B–A gap
is 0.171 mm. At 180° the latch still shows 0 tooth interference, hole
clearance holds, and leaf A still clears B and the tooth by 3.9 mm.

Export (gitignored) lives under `export/long/` and `export/long-previews/`
(`print-layout-bed.png`, `leaf-closeup.png`, `assembly-closed-long.png`,
`splice-seam-closeup.png`, `seam-cross-section.png`). The X1C slice is
`export/crocodile-clip-long-n29-x1c.gcode.3mf`: model 2 h 35 m 48 s,
total 2 h 44 m 26 s, 38.70 g / 12.77 m, 75 layers, green `#00AE42`,
tray 0, same designer process as v3.8, real `M620 S0A`. Check passed;
print not started.

## Orthograph

Review of this project happens in Orthograph by default, in document
`01M73G6MAMAZ5X5VMMK5XBF655`. Open that document before finalizing a
placement. Stage a *printed* (visualization) 3MF under
`~/.orthograph/files/`, then `orthograph_place_model` as a draft, bind
the hinge, and finalize. Details, slider conventions, and the actual
long-clip space and view ids:
[docs/orthograph.md](../../docs/orthograph.md).

The long-clip space is `01M8E8FKF5CX4W1JF78KP84HCG`, view
`01M8E8GZKQJBV5RZ8TSWMFXV32`, sitting immediately to the right of the
v3.8 view. The `jaw` slider is 0–180° (default 180, hinge on B + tooth
+ B leaf about `[125.29273, 130.52351, 6]`). Length is a choice of
pre-built meshes (N=29 default, with leaf A; N=26 has no A-tip leaf
yet), because Orthograph cannot regenerate the splice from a number.

Marcelo's pad strokes on these spaces are design input: quote the
stroke id in the source when you fit one.

## Licence, again

Standard Digital File License. Personal printing only. Do not commit or
push the official 3MF, slices, or redistributable derivatives of the
official mesh.
