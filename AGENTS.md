# Agent instructions

This is Marcelo Cantos's `threedee` repo: CAD and print tooling for parts
he designs and prints on a Bambu Lab X1 Carbon. Threedee (Grok Bot) owns
the checkout. Other agents should be able to pick it up from this file
and the documents it links.

Work in this checkout on Colossus. Do not commit, push, or start a print
without Marcelo's explicit yes. Do not edit `bullseye.yaml` by hand.

## How a part gets made

1. Look, then measure or ask. Before asking Marcelo to measure anything,
   use what already exists: photos already in the conversation (silkscreen
   is readable, and positions scale from a known pitch such as 2.54 mm
   header pads) and the manufacturer's board files, drawings and
   datasheets. Ask only for what those cannot settle. Tag every dimension
   with its source (see
   [Giving dimensions a source](#giving-dimensions-a-source)).
2. Build a parametric model. Settings live at the top of the script, with
   real physical ranges and meaningful defaults, expressed from the user's
   point of view (a jaw opening in degrees, a length in millimetres) rather
   than from an implementation detail.
3. Review with Marcelo in Orthograph **by default**. Push a moving,
   jointed model he can orbit, drag, and sketch on; also show still
   previews (assembly, cross-section, print orientation, and a swing check
   if anything moves). Details: [docs/orthograph.md](docs/orthograph.md).
4. Wait for his yes on the design.
5. If the part has to fit something, print a fit coupon before the whole
   part (see [Fit coupons](#fit-coupons)). The steps below apply to the
   coupon first, then to the part.
6. Slice in Bambu Studio only, on this machine, with the profile agreed
   for that part. How the CLI and presets are driven:
   [docs/printing.md](docs/printing.md) and
   [docs/bambu-tools.md](docs/bambu-tools.md).
7. Upload the `.gcode.3mf` over FTPS, then run `tools/bambu/send.py --check`.
8. Start the print only after a further explicit yes. Never treat a
   slice, an upload, or a passing `--check` as permission to print.
9. After the print, photograph the part (`tools/bambu/snap.py`) and fold
   what you learn back into the model and the project README.

## Orthograph

Design review happens in Orthograph. That is not a nice-to-have: Marcelo
orbits the model on his tablet, drags joints, and draws on the surface,
and those strokes have been the actual design input (the crocodile-clip
tooth flare, plan-view nose, and front-face ramp all started as pad
sketches on a placed model). Still PNG previews help, but they do not
replace a live space.

The connector is the `user-orthograph-tailnet` MCP, talking to the
Orthograph daemon on this machine over the tailnet. The crocodile-clip
work lives in document `01M73G6MAMAZ5X5VMMK5XBF655` (title
`orthograph · 2026-11-11`). That document is **not** always the open one;
open it before you finalize a placement. Stage meshes under
`~/.orthograph/files/` and place them with `orthograph_place_model`
(draft, then parameters and views, then finalize). There are no
checked-in wrapper scripts: you call the MCP tools directly.

Do not modify Orthograph itself. If a capability is missing, open a
request with `orthograph_request`. Full conventions, worked clip
examples, slider rules, and current limits:
[docs/orthograph.md](docs/orthograph.md).

## Printer

The printer is a Bambu Lab X1 Carbon, LAN Only, at `192.168.1.138`,
0.4 mm nozzle (since 2 November 2026), 256 mm square bed, textured PEI,
AMS tray 0 = slot 1. The access code lives in Bambu Studio's config on
this machine and is read at runtime. Never print, echo, hard-code, or
commit it.

Each material has a protocol in `tools/bambu/protocols.py` that the
tools enforce: slicer settings, the AMS tray's material, a warm chamber
where the material needs one, and a plate warm for PLA (`warm_bed`,
`warm_minutes`) before the start. That plate wait is not part of
`--check`. Things only Marcelo can confirm stay on the protocol. A
material with no protocol does not print. See
[docs/printing.md](docs/printing.md#material-protocols).

The usual starting profile in this repo is `0.20mm Standard @BBL X1C`.
High-detail or living-hinge work, including the crocodile clip, uses
`0.16mm High Quality @BBL X1C` plus designer overrides. Both are
described in [docs/printing.md](docs/printing.md).

## Structure

- `projects/` — One generator script per part, named after the part
  (`starlock_holders.py`, `triton_lifter.py`, and the others).
- `projects/crocodile-clip/` — Crazy Crocodile Clip: official jaws plus
  a hinge-centred thumb-release (v3.8, printed and approved) and a
  parametric elongated variant (`crocodile_clip_long.py`). See that
  folder's [README](projects/crocodile-clip/README.md).
- `projects/export_part/` — Shared `export_stl`, `export_step`, and
  `preview`. Individual projects keep their own geometry.
- `tools/bambu/` — LAN tools for the X1 Carbon (flatten, send, status,
  monitor, camera snap, light, FTPS). See
  [docs/bambu-tools.md](docs/bambu-tools.md) and
  [tools/bambu/README.md](tools/bambu/README.md).
- `tools/geometry_record.py` — STEP and STL identity of the original
  17 PARTS. The default `make` build also includes the crocodile thumb
  release and the dress-dummy foot. `make geometry-check` rebuilds the
  original 17 PARTS and does not include the thumb release or the foot.
  See [docs/libraries.md](docs/libraries.md).
- `docs/` — Geometry baseline and after-change identity records, review
  notes, and the operating guides this file points to
  (`orthograph.md`, `printing.md`, `bambu-tools.md`, `libraries.md`).
- `hygiene.yaml`, `bullseye.yaml` — Check config. `hygiene.yaml` may be
  edited directly; `bullseye.yaml` may not (use the Bullseye MCP or CLI:
  open, query, commit).
- `Makefile` — `make` with no target builds the default set. `make
  export/.starlock_holders.stamp` builds that one part. Needs `uv sync`
  first.

There is no in-repo kinematics library, and no checked-in Orthograph
push script.

## Build and Python environments

CAD work goes through `uv` and the worktree `.venv`:

```sh
uv sync
make                                 # default set
make export/.starlock_holders.stamp  # that one part
uv run --frozen --offline python projects/crocodile-clip/crocodile_clip_long.py
```

That environment pins `build123d` 0.13.0, plus `numpy`, `manifold3d`,
and OCP. It does **not** include `paho-mqtt` (needed by the Bambu MQTT
tools) or `trimesh`.

Interactive `python` on this machine is often `~/.py/bin/python`, a
separate interpreter with `paho-mqtt`, `trimesh`, `build123d`, and
`manifold3d`. If `VIRTUAL_ENV` points at `~/.py`, `uv run` warns and
still uses `.venv` unless you pass `--active`. Use `uv run --frozen
--offline` for anything the Makefile would build. Use an interpreter
that has `paho-mqtt` (typically `~/.py/bin/python`) for
`tools/bambu/send.py`, `status.py`, `monitor.py`, and `light.py`, or
install `tools/bambu/requirements.txt` (`paho-mqtt>=2.0`) into the
environment you actually run those scripts from. Do not silently add
`paho-mqtt` to the project's `pyproject.toml`.

More on libraries, the `geometry_record` parts list, and this split:
[docs/libraries.md](docs/libraries.md).

## Conventions

- Prefer the [build123d](https://build123d.readthedocs.io/) algebra API
  (`Part + Part`, `Part - Part`, `Part & Part`,
  `fillet(shape.edges(), radius=…)`). The builder API is available when a
  feature is awkward in algebra alone (certain holes, a workplane stack,
  loc-plane sweeping).
- Almost never use an epsilon. If a boolean needs a 0.001 mm "nudge" or a
  `max(current, 0.001)` floor, the model is the bug — fix the construction
  so the operation is exact.
- Filenames: underscores in Python (PEP 8), hyphens in exported artifacts
  (`rotary_bearing.py` → `export/rotary-bearing.stl`).
- Geometry is driven by named constants: line widths, layer heights, and
  fit clearances. Derive further dimensions from those. A "2 mm wall" is
  `2 * LINE_WIDTH` (or whatever the real multiple is), not a magic 2.
- Anything that has to fit gets a coupon print before the full part is
  committed to a fit (see [Fit coupons](#fit-coupons)).

## Designing for the printer

The parts in this repo are meant to be printed, usually in PLA on a
0.4 mm nozzle. Treat `0.20mm Standard @BBL X1C` as the default starting
profile (it is also what `tools/bambu/flatten.py` emits if you omit
`--process`). Use `0.16mm High Quality @BBL X1C` plus documented
designer overrides when the part needs it — the crocodile clip does.

- Walls are whole numbers of lines, at least two (one outline plus one
  inner wall), unless a single-wall skin is a deliberate, named
  exception.
- Heights are whole layers, except where a part README says the slicer
  rounds a measured thickness. The dress-dummy foot is one: 9.5 mm
  total, 2.65 mm ribs, 0.20 mm layers.
- Clearances are named by the kind of fit, not copied as raw millimetres
  from a previous part.
- Prefer a snap-off anchor leaf at a thin extremity over a brim when the
  first-layer footprint is the problem (proven on crocodile-clip v3.3).
  See [docs/printing.md](docs/printing.md) for the rest of the print
  lessons.
- If anything articulates, run a swing (and latch) check through the
  full motion and show it, in Orthograph and in stills, before slicing.

## Fit coupons

A clearance in the source is a guess until plastic has met the real
object. So when a part has to fit something (a circuit board, a shaft,
a socket, another printed part, itself when it moves), print a sample of
the fits first and the whole part second. A coupon costs minutes and
grams; a full part that does not fit costs the whole print and tells you
about only the first fit that failed.

- **Cut it from the real model.** The coupon is the part intersected with
  a slab or a box, not a redrawn test piece, so it cannot drift from the
  part. Keep the cut as a named span in the source and export the coupon
  beside the full part.
- **Put every fit in it.** Choose the smallest piece that contains each
  named clearance at least once, and assert that in a test (the span
  covers the peg, the joint, the hole, and so on).
- **Show it before printing it.** Place the coupon in Orthograph as its
  own model, on the objects it will be tried on, with a numbered list of
  what to check. Marcelo should know what the pieces are and what to do
  with them before they are on the bed.
- **Say what the cut changes.** An open-ended slice of a box is more
  flexible than the box. Note anything the coupon cannot tell you.
- **Record the result and change the constants.** Write what was tight,
  loose or right in the project README, then change the named clearances
  from it. Until then, every report on the part says its fits are
  untested.
- **Skip it only when nothing has to fit**, and say so.

## Giving dimensions a source

Every number that describes the physical world has a source, written
next to the constant (or in a short block above a group of them):

- `MEASURED` — taken off a real object, with the instrument and the date
  if they are known.
- `DESIGN` — a choice we made, not a measurement (a clearance, a preferred
  wall, a fillet we picked).
- `DRAWING` — read from a manufacturer drawing or datasheet, with a
  reference.
- `PHOTO` — taken from a photograph or a screenshot, with low confidence
  unless corroborated.
- `ESTIMATE` — a guess, to be replaced.

Do not leave a bare `12.0` when you know it was measured on the official
jaw, or when it was a design clearance. If two sources disagree, record
both and say which one the model uses.

## OpenSCAD porting

When translating an OpenSCAD model into build123d:

- OpenSCAD's `cube(s, center=true)` and `cylinder` defaults do not match
  build123d's. Recentre explicitly.
- `$fn` fragments become a `Circle` or `Cylinder` with an explicit
  `align` and, if needed, a tessellation count. Do not rely on a global
  fragment setting.
- `hull()` and `minkowski()` have no cheap one-liner. Rebuild the
  intended shape (often a `make_hull` of known vertices, or an offset
  plus extrusion) rather than hoping a boolean approximates it.
- Colors in OpenSCAD are debugging, not geometry. Drop them unless the
  export needs a painted 3MF for Orthograph.

## Approval and delivery

- Never start a print, commit, or push without an explicit yes for that
  action. A yes to slice is not a yes to print. A yes to print is not a
  yes to commit.
- Do not edit `bullseye.yaml` by hand. Use the Bullseye tools, which
  keep `content_hash` consistent.
- The default branch is `master`. Leave uncommitted work uncommitted
  until asked.
- Do not commit official third-party models that the project README
  marks as personal-print only (the Crazy Crocodile Clip official 3MF
  is one).
- 3MF project files used for slicing come from Bambu Studio. A Python
  "printed" 3MF for Orthograph is a visualization, not a slicer project.

`AGENTS.md` and `agents.md` are the same file (a hard link). `CLAUDE.md`
points here and states the Gates (`@AGENTS.md`, build with `make` after
`uv sync`, profile `base`, `pr-workflow: skip`).
