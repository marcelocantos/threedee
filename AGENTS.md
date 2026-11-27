# threedee

Parametric 3D parts for 3D printing, built with
[build123d](https://github.com/gumyr/build123d) (Python).

This is the shared instruction file. `CLAUDE.md` points here.

## Structure

- `projects/` — Part designs, command-line generators, and project tests
- `projects/trolley-key/` — Shopping trolley coin substitute (ring hook), with source, README and local exports
- `projects/scale-rails/` — One-piece under-shelf cradle (two rails joined by a back wall) for the Soehnle kitchen scale, with source, README and local exports
- `projects/puzzle-tray/` — Tray for a 3 × 3 wooden picture-cube puzzle (replaces its cardboard box), with source, README and local exports
- `projects/express-1m2-stand/` — Open lattice stand holding an OWC Express 1M2 SSD upright on its long edge, fins vertical, 10 mm off the table, with source, README and local exports
- `projects/mixer-stand/` — Upright nose-down stand for a Braun MultiQuick stick-blender motor body: 45° cone seat for the coupling tip, loose guide sleeve round the wide ring, 140 mm round base, with source, README and local exports
- `projects/ascut/` — Measurement-driven dovetail mate and calibrated thickness gauge
- `projects/haberdasher/` and `projects/dissections/` — Printable dissection trays and tiles with exact geometry tests
- `export/` — Build output (STL + STEP), gitignored
- `tools/bambu/` — Local LAN tools for the Bambu X1 Carbon (preset flattening, FTPS upload, MQTT print/status, camera stills). Credentials are read from Bambu Studio at runtime; see `tools/bambu/README.md`.
- `bullseye.yaml` — Convergence targets (edit via the bullseye tools, not by hand)

## Build

The CAD kernel is the pinned `build123d` release in `pyproject.toml`
(`uv.lock` pins the transitive set). `make` runs it with
`uv run --frozen --offline` from the worktree `.venv`, not from a
global interpreter.

```bash
uv sync     # Create .venv and install the lockfile
make        # Build the default part set to its export/ directories
make clean  # Remove the default build outputs
```

## Conventions

- Part generators can run as scripts and export STL and STEP
- The default Make targets share STL, STEP and viewer calls through `projects/export_part/`
- Use build123d's algebra API (operators `+`, `-`, `&`) for combining solids
- No epsilon hacks — BREP handles coincident faces correctly
- File names use underscores in Python, hyphens in exports

## Designing for the printer

Parts are printed on the Bambu X1 Carbon with a 0.4 mm nozzle, normally at
0.2 mm layers. What is drawn is not what comes off the bed, so every design
accounts for the printer in its source, not in the slicer and not by luck.

- **Name the printer and the clearances.** Give the source a `line`
  (0.42 mm outer-wall width) and a `layer` constant and a short list of
  named clearances. No bare `0.3` inside the geometry.
- **Walls are whole lines.** Size walls, ribs, tongues and skirts as a whole
  number of lines, and at least two lines (0.84 mm) for anything that
  carries load or flexes.
- **Heights are whole layers.** The same for floors, roofs, thin skins and
  steps in z.
- **Clearances are drawn per side, by kind of fit.** Start from: 0.2 mm
  snug against a part measured with calipers, 0.15 mm for one printed face
  sliding on another, 0.2 mm radial for a peg in a hole, 0.4 mm where the
  mating part's size or position is not measured. A cavity or hole prints
  up to 0.1 mm a side smaller than drawn, and the first layers on the bed
  spread wider still, so keep close fits off the bed or give them more.
- **A fit is untested until a coupon has printed.** These numbers are
  starting values. Before printing a part whose fit matters, print a small
  coupon that has the real fit features (a slice of the pocket, a peg, a
  length of the joint), try it on the real object, and write the result in
  the project README. Change the constants from what the coupon shows.
- **Say how it prints.** Record the print orientation and whether it needs
  supports, and check both against the geometry.
- **Report it.** When presenting a design, say which clearances it uses and
  whether they have been tested.

## Dimensions of the things a part must fit

- **Look before asking.** Before asking the owner to measure anything, use
  what already exists: photos already in the conversation (silkscreen is
  readable, and positions scale from a known pitch such as 2.54 mm header
  pads), the manufacturer's board files (Eagle and KiCad files give exact
  pad and hole positions and the netlist), dimension drawings and
  datasheets. Ask only for what those cannot settle, and say why it
  matters.
- **Every dimension carries its source** in the code: `MEASURED`, `DESIGN`
  (manufacturer's design file), `DRAWING`, `PHOTO` or `ESTIMATE`. An
  estimate that a fit depends on stays listed in the project README until
  it is measured.
- **Cross-check published STEP models.** They are the weakest source. In
  `(removed)`, values read from them had two buttons and an LED on
  the wrong side of the board and the mounting holes 1.25 mm out; the
  owner's photo and Adafruit's board file corrected both.
- **Read the netlist too** when the part houses electronics. The same
  check found a reset line that would have been left floating.

## Porting from OpenSCAD

Every defect in the 2026-09 port audit came from one of these:

- `Cylinder`, `Cone`, `Box` are centred on all axes; OpenSCAD `cylinder`
  is base-aligned and `cube` corner-aligned. Use
  `align=(Align.CENTER, Align.CENTER, Align.MIN)` for cylinders and cones,
  `align=(Align.MIN,)*3` for cubes. Never pass a bare scalar `Align.MIN`:
  it applies to all three axes and slides a cylinder off its own axis.
- No `BuildPart`. `Pos(...) * Shape(...)` inside a builder adds the
  unlocated copy and discards the located one.
- `minkowski` with a sphere is an outward `offset(kind=Kind.ARC)`, not a
  `fillet`. BOSL2 `rounding=` is a fillet.
- `rotate([a, b, c])` is extrinsic: `Rotation(X=a, Y=b, Z=c,
  ordering=Extrinsic.XYZ)` when more than one angle is nonzero.
- `cylinder($fn=N)` with small N is a deliberate polygon (first vertex on
  +x); port it as `RegularPolygon`, not a circle.
- `Polygon` points must be counterclockwise; clockwise gives a reversed
  face that never fuses with its neighbours.

## Delivery

Pushed to master.
