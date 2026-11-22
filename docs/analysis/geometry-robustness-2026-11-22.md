# Geometry robustness of threedee (2026-11-22)

Question: is the geometry robust? Each part script must give manifold,
watertight, positively oriented output with no self-intersection, with walls
and features large enough to print, for every parameter value it accepts.

Answer, in short: **not uniformly.** Of the 17 default builds, 14 pass every
check. Three do not. rotary-bearing's shipped STL is open (4 boundary edges).
bosch-adapter's solid self-intersects at a tangent snap tab, and 25 of 26
swept parameter sets break at least one invariant. router-bit-rack's solid is an invalid BREP
(`is_valid` is False). All three come from exact tangency or coincidence that
the port carried over from SCAD, where faceted circles hid it. No script
checks the validity of what it exports except scale-rails (one valid solid)
and the dissection tray (`is_valid`), and neither checks the mesh.

Base: `master` `09a057d`. Tools: build123d 0.13.0 (OCCT via OCP), numpy 2.5.5
and scipy 1.18.1, all from the locked `.venv`. Nothing was added. Owner
decisions excluded from judgement, per the coordination ledger: the magnet
tube's 0.5 mm wall and the nailgun tip's open end.

## What the system is

threedee is a set of standalone build123d scripts, one per printable part,
each run by `make` from an export directory. A script sets top-level
constants (mm), builds a solid with BREP booleans, fillets and offsets, and
hands it to `projects/export_part/` (a pass-through to build123d's
`export_stl` and `export_step`). There is no shared geometry library beyond
that wrapper. The only shared numeric code is in `projects/haberdasher/
geometry.py` and `projects/dissections/cabinet.py` (exact polygon geometry
for the dissection trays) and `projects/ascut/` (a measured dovetail and a
gauge). The larger, newer parts (scale-rails, puzzle-tray,
express-1m2-stand, mixer-stand) guard their parameters with `ValueError`;
the twelve SCAD ports (`projects/*.py`) have no guards. `tools/
geometry_record.py` freezes volume, bounds, face counts and mesh hashes of
the default builds; it detects change, not invalidity.

Units are millimetres throughout; every script's constants are commented in
mm and the STL writer has no unit field. No unit mismatch was found.

## Tooling

All under `docs/analysis/geometry-robustness-2026-11-22/` (no `test_`
prefix, so the repository's pytest and `make` ignore it):

- `meshcheck.py`, an independent validator. BREP layer: solid count,
  `BRepCheck_Analyzer`, closed shells, `BRepAlgoAPI_Check` (self-interference
  and small edges) per solid, pairwise overlap of the solids in a compound.
  Mesh layer, on the binary STL that build123d writes at the script's own
  tolerance: vertices welded on exact float32 coordinates; every undirected
  edge used exactly twice and once in each direction; degenerate triangles;
  signed volume against the BREP volume; connected components; and
  normal-ray wall thickness and air gap at area-weighted random surface
  points. A nearest hit within 60 degrees of parallel to the ray is the
  neighbouring face of an edge, not a wall, and the sample is dropped; so
  wedges sharper than 60 degrees still read as thin, and duller corners do
  not.
- `calibrate.py`: checks the validator on shapes with known answers. A 0.6 mm
  plate reads 0.600; a 0.5 mm tube reads 0.4998; a fused coincident-face pair
  is one valid solid; two boxes touching on an edge give 1 non-manifold edge
  and 2 misoriented edges; an overlapping two-box compound is reported as a
  500 mm³ overlap.
- `sweep.py`: runs a part script whole, with chosen top-level numeric
  assignments replaced, and a stand-in `export_part` that captures the shape
  the script would write (with the script's STL tolerance). The script's own
  `ValueError` guards define the accepted range: only accepted sets are
  judged. `run_sweeps.sh SEED N model...` does one-at-a-time ±25 % on every
  sweepable constant plus N random sets (each constant perturbed with
  probability 0.35 by a factor in [0.75, 1.25]); `summarise.py` lists the
  violations.
- `degenerate.py`, `repro_rotary_tangent.py`, `repro_bosch.py`: the
  near-degenerate cases and the reproductions below. `probe_*.py` locate
  faults (BRepCheck face checks, self-intersection sub-shapes, open edges).
- `results/`: the JSONL records every figure here is taken from.

## Invariants

Each is a sentence the validator checks. "Maintained" says where the code
keeps it; "Breaks" says how it fails.

| # | Invariant | Maintained | Breaks | Status |
|---|---|---|---|---|
| I1 | The exported STL is closed: every edge is shared by exactly two triangles, in opposite directions. | Nowhere explicitly; relies on OCCT meshing a valid solid. | Zero-width features (tangent circles) where the mesher leaves a crack. | **Violated**: rotary-bearing default (D1); bosch-adapter under ±25 % sweeps (D2). |
| I2 | Each printed body is one solid that passes `BRepCheck_Analyzer`. | scale-rails (`len(solids) == 1 and is_valid`), dissection tray (`is_valid`); no other script. | Booleans on coincident or tangent faces. | **Violated**: router-bit-rack default (D3). |
| I3 | No solid self-intersects (`BRepAlgoAPI_Check`). | Nowhere. | Tangent contact inside one solid. | **Violated**: bosch-adapter default (D2). |
| I4 | Mesh signed volume is positive and within 1 % of the BREP volume. | Nowhere; follows from I1 and I2. | Open or inverted mesh. | Holds for all 17 defaults; violated in two bosch sweep sets (mesh 17,471 mm³ against BREP 15,851). |
| I5 | Separate solids in one exported compound do not overlap and do not touch. | By spacing constants (led-stumps 12 against d = 10; starlock rails 2 × 12.6 against 12.6). | Spacing ≤ size; no guard. | Holds at defaults; led-stumps at `spacing = 10` (tangent) gives 6 non-manifold edges. |
| I6 | The model's solid count is the same for every accepted parameter set. | Implicit. | A fuse that fails silently leaves separate bodies. | **Violated**: bosch-adapter `d = 1e-6` gives 4 solids of 248 mm³ in total (D2). |
| I7 | Walls are at least two 0.4 mm perimeters (0.8 mm) except at deliberate edges. | Parameter choices; puzzle-tray checks `skin_thickness`; scale-rails checks skins against rounding. | Thin constants; acute wedges. | Holds at defaults apart from deliberate thin features (table below). |
| I8 | Designed clearances hold for every accepted value (e.g. scale-rails `clearance`, express `fit_clearance`, mixer `guide_clearance`). | Arithmetic in each script; the four newer parts guard the ones that can collide. | Unguarded combinations. | Holds by argument for the guarded parts; sweeps below. |
| I9 | Every edge the script asks to round is rounded, or the build fails. | scale-rails `blend()` retries and then **records and continues**. | OCCT fillet failure. | Holds at the default (`unrounded` empty); a refused fillet would not fail the build (F2). |
| I10 | Degenerate inputs fail with a `ValueError` naming the parameter, not an OCCT exception or wrong geometry. | Four newer parts. | SCAD ports have no guards. | Violated for magnet-tube `flare = 0` (OCCT "cone with two identic radii") and catflap `drop_r = 1e-4` ("offset Error"); low severity. |
| I11 | Lengths are millimetres; no script mixes units. | Convention, comments. | — | Holds by reading. |

## Default builds

All 17 registered parts, 3000 thickness samples each (`results/defaults-all.jsonl`):

| Part | Solids | Validator problems | Least wall | Where, and why |
|---|---|---|---|---|
| baby-gate-latch | 2 | none | 0.08 mm | arrowhead barb, a 58 degree point by design |
| bosch-adapter | 1 | **self-intersecting solid** | 0.21 mm | D2 |
| catflap-rpi | 1 | none | 1.25 mm | |
| led-stumps | 14 | none | 2.75 mm | |
| machinist-square-mount | 1 | none | 2.97 mm | |
| magnet-tube | 1 | none | 0.50 mm | owner decision; not judged |
| nailgun-tip | 1 | none | 0.75 mm | slot floor between the cavity and the slot |
| rotary-bearing | 1 | **4 open edges, 4 zero-area triangles** | 1.40 mm | D1; the zero-area triangles are the apexes of the pointed pins |
| router-bit-rack | 1 | **BRepCheck invalid, self-intersecting** | 0.63 mm | D3 |
| screw-box-partitions | 1 | none | 0.80 mm | recess floor (`0.8`, by design) |
| starlock-holders | 4 | none | 0.05 mm | 45 degree knife edge where each countersink meets the rail's underside, by design |
| triton-lifter | 2 | none | 0.003 mm | gear heel, near z = 0; see U2 |
| ring-hook | 1 | none | 2.37 mm | |
| scale-rails | 1 | none | 0.20 mm | brim hinge strip (`brim_layer`), by design |
| puzzle-tray | 1 | none | 1.20 mm | cavity skin (`skin_thickness`), by design |
| express-1m2-stand | 1 | none | 1.04 mm | |
| mixer-stand | 1 | none | 2.87 mm | |

Least air gaps near zero (express 0.008 mm, scale-rails 0.014 mm,
router-bit-rack 0.051 mm) are acute re-entrant crevices where two faces meet
at a shallow angle, such as a mount disc crossing a beam face at 34 degrees
in router-bit-rack. They are not clearances.

## Confirmed defects

### D1. rotary-bearing's STL is closed (it is open at four tangent points)

Severity: medium. The shipped STL has 4 boundary edges and an Euler
characteristic of 1, so slicers must repair it. BREP validity does not catch
it.

Mechanism: `projects/rotary_bearing.py:52-53` sets
`radius = sqrt(2) * hw + corner_radius`, which is exactly the reach of the
rounded recess's corner arcs (`RectangleRounded(2*hw + 2*corner_radius, ...,
corner_radius)` at line 63). The ring cut `cut_outer` (line 68) has that
radius and ends at z = 2t, where the recess starts. So at z = 2t the ledge
between the recess and the ring is zero wide at four points, and the mesher
leaves a crack at one of them (near (−75.3, −75.3, 2.8)). The tangency holds
for every `size` and `corner_radius`, because the formula makes it exact.

Reproduction: `repro_rotary_tangent.py`, and the real script run in a scratch
directory, whose `rotary-bearing.stl` reads 4 boundary edges:

    as shipped       corner reach 106.5405  ring 106.5405  open edges 4  euler 1  valid True
    ring cut +0.05   corner reach 106.5405  ring 106.5905  open edges 0  euler 2  valid True
    ring cut -0.05   corner reach 106.5405  ring 106.4905  open edges 0  euler 2  valid True

Smallest fix: move the ring cut off tangency, for example `radius=radius +
0.05` in `cut_outer` (or inset the recess corners). The owner chooses which
side, since the ledge's shape changes.

### D2. bosch-adapter is one solid with no self-intersection for every accepted value (it holds for none)

Severity: medium-high. The shipped solid fails `BRepAlgoAPI_Check`. The fix
for the earlier cracks rests on one epsilon, and 25 of 26 swept parameter
sets broke at least one invariant. At `d = 1e-6` the build exports 4 solids with
248 mm³ in total (the part is 15,984 mm³) and exits 0.

Mechanism, part 1 (default): each snap-tab blob, a sphere and cylinder of
radius `dot` scaled by (2, 1, 0.2), is centred at `hslotmid + dot`
(`projects/bosch_adapter.py:104`), so it is tangent to the tab slot's end
plane at `hslotmid` for every `dot`. `BRepAlgoAPI_Check` reports
`BOPAlgo_SelfIntersect` between the blob's B-spline face and the plane face
at z = 13.54 (`probe_check.py`). Moving the tab by 0.05 mm either way clears
it.

Mechanism, part 2 (the epsilon): `d = 0.001` (line 15) nudges the cuts that
would otherwise graze, as its comment says. The result is not monotone in
`d`:

    as shipped                   solids 1 volume   15984.1 valid True self-intersecting 1 open 0 non-manifold 0
    tab moved +0.05              solids 1 volume   15984.2 valid True self-intersecting 0 open 0 non-manifold 0
    tab moved -0.05              solids 1 volume   15984.1 valid True self-intersecting 0 open 0 non-manifold 0
    d = 0                        solids 3 volume   15980.5 valid True self-intersecting 0 open 0 non-manifold 24
    d = 1e-06                    solids 4 volume     248.4 valid True self-intersecting 0 open 0 non-manifold 0
    d = 1e-05                    solids 10 volume    1302.9 valid True self-intersecting 0 open 0 non-manifold 0
    d = 0.0001                   solids 1 volume   15980.8 valid True self-intersecting 1 open 105 non-manifold 0
    d = 0.0003                   solids 1 volume   15981.6 valid True self-intersecting 1 open 283 non-manifold 0
    d = 0.003                    solids 1 volume   15992.3 valid True self-intersecting 1 open 0 non-manifold 0
    d = 0.01                     solids 1 volume   16017.1 valid True self-intersecting 1 open 0 non-manifold 0

Sweep (`results/sweep-bosch-adapter-s20261122.jsonl`, seed 20261122): 26
accepted sets, 25 with violations (self-intersection in most). Open meshes (108–123 boundary edges) at
`chordlo = 10.125` alone and at two random sets; 2 non-manifold edges at
`dot = 1.5`, `dot = 2.5` and `hslotmid = 14.075`; two random sets with mesh
volume 2 % and 10 % off the BREP volume.

Smallest fix: take the tab off tangency (centre at `hslotmid + dot + δ` with
δ clearly positive, or sink it into the wall), and build the shells so that
no cut grazes, for example by making the bore cones overrun their solids by
a millimetre rather than by `d`. Then assert one valid, non-self-intersecting
solid before export.

### D3. router-bit-rack is a valid BREP (its bottom face has intersecting wires)

Severity: medium. `result.is_valid` is False for the shipped build. The STL
from it happens to be closed and consistent, so the print is fine today, but
any later boolean on this shape, or a different mesher, may fail.

Mechanism (narrowed, not fully explained): `BRepCheck_Face` on the z = 0
face (97 wires, 19,513 mm²) gives `BRepCheck_IntersectingWires` for
`IntersectWires`, `ClassifyWires` and `OrientationOfWires`
(`probe_face.py`). No pair of its wires is within 0.05 mm, and no single
wire self-intersects by `BRepCheck_Wire.SelfIntersect`, so the intersection
is one that OCCT's wire classifier finds and these probes do not. The face
is made by the clip at z = 0 (`projects/router_bit_rack.py:116`) through the
slot cylinders tilted by `slot_tilt`: at `slot_tilt = 0` the result is
valid; at `14.9` and with `padding = 4` it is invalid.

Reproduction: `uv run python sweep.py router-bit-rack --default` reports
`BRepCheck invalid`; the three-line check
`sweep.run_model('router-bit-rack', {'slot_tilt': 0}, check=False)['_shape'].is_valid`
is True, False for 14.9.

Smallest fix: unknown until the wires are identified. Candidates: clip each
tilted cylinder before the big fuse instead of clipping the fused grid, or
fuse the slot cylinders after the clip with their bottoms cut flat. Either
needs the validity check added to confirm.

## Design findings (not defects)

- **F1. No script validates its export.** Only scale-rails and the tray check
  BREP validity, and none checks the mesh. `tools/geometry_record.py`
  compares the default build to a frozen record, so it would freeze D1–D3 as
  correct. Change: a shared `export_part.check(shape, solids=n)` that runs
  `is_valid`, `BRepAlgoAPI_Check` and the edge-manifold count before writing,
  failing the build. Cost: about 40 lines; BRepAlgoAPI_Check takes 2 minutes
  on router-bit-rack, so it may need to be optional for the slow part.
- **F2. scale-rails turns a refused fillet into success.** `blend()`
  (`projects/scale-rails/scale_rails.py:368`) retries one edge at a time
  and then appends to `unrounded` and carries on; the script prints the list
  and exits 0. A parameter change that defeats a fillet ships a part with a
  sharp edge without failing. Change: fail when `unrounded` is non-empty
  unless a flag accepts it. Cost: three lines.
- **F3. Tangency is designed in, by formula.** D1 and D2 are both exact
  tangencies computed from the parameters (a circumscribed radius; a centre at
  plane + radius), so no parameter change escapes them. SCAD hid them with
  faceted circles. A one-line review rule in AGENTS.md's porting list would
  catch the next one: "an exact tangency in SCAD is a crack in BREP; offset it
  or overlap it by a stated amount".
- **F4. Epsilon nudges are single points.** bosch-adapter (`d = 0.001`) and
  starlock-holders (`e = 0.001`) rely on one epsilon. starlock-holders is
  robust to it (`e = 0` and `1e-7` give the same valid result), because its
  cones overrun the rail; bosch-adapter is not (D2). AGENTS.md already says
  "no epsilon hacks"; these two predate that rule.
- **F5. The SCAD ports have no guards** (I10): degenerate constants give OCCT
  exceptions (`flare = 0`, `drop_r = 1e-4`) or touching bodies
  (`led-stumps spacing = 10`). Low value to fix unless the parts get
  parameters on the command line.

- **F6. Two fit checks for one tray.** `projects/haberdasher/geometry.py:600`
  and `projects/dissections/cabinet.py:606` both test "every kerfed tile
  vertex is at least 0.98 × kerf inside the pocket", by different routes
  (signed distance on a convex pocket; ray cast plus edge distance). At
  `kerf = 0` the haberdasher is rejected (a vertex on the boundary reads a
  hair negative) and the other three trays are accepted, with tiles exactly
  the pocket size and no clearance (`results/tray-kerf.jsonl`). Neither
  check demands a positive clearance. Change: one containment function,
  and a minimum kerf (say 0.1 mm) in `build_print`. Cost: small; the
  existing exact tests in `test_cabinet.py` and `test_haberdasher.py` cover
  the polygons.
- **F7. Fixed counts against swept sizes.** screw-box-partitions cuts a fixed
  9 × 11 drain-hole grid at 4 mm pitch round the centre while `h` and `w` are
  constants beside it. At `h = 33.49` (−18 %) the outer holes break through
  the body's edge and leave a 0.06 mm sliver at (0.10, 20.92, 1.0); with
  `c = 4.45` a 0.03 mm sliver at the chamfer. The grid should be derived
  from `h` and `w` (or guarded) if those are ever changed.

## Sweeps

Seed 20261122. One-at-a-time ±25 % on every top-level numeric constant
(guard thresholds, bed and material constants excluded), plus 12 random
multi-constant sets per part; 300 thickness samples a run. Only top-level
constants are swept; constants inside functions (rotary-bearing's
`base_plate` arguments, triton-lifter's gear arguments, the dissection
specs) are not, which is why rotary-bearing has 18 runs.

| Part | Runs | Rejected by the script | Crashed | With violations | Least wall seen |
|---|---|---|---|---|---|
| baby-gate-latch | 18 | 0 | 0 | 0 | 0.04 mm (barb point) |
| bosch-adapter | 26 | 0 | 0 | **25** | 0.06 mm |
| catflap-rpi | 38 | 0 | 0 | 0 | 0.12 mm |
| nailgun-tip | 30 | 0 | 0 | 0 | 0.09 mm |
| rotary-bearing | 18 | 0 | 0 | **18** (D1, 4 open edges in every run) | 1.40 mm |
| screw-box-partitions | 22 | 0 | 0 | 0 | 0.003 mm (F7) |
| starlock-holders | 30 | 2 (OCCT fillet failure: `tab_t = 1.5`, `rounding = 1.0`) | 0 | 0 | 0.07 mm |
| ring-hook (cut short) | 8 | 2 (OCCT fillet failure: `ring_r = 5.06`, `foot_r = 7.5`) | 0 | 0 | 1.32 mm |

"Rejected" counts any `ValueError`. For starlock-holders and ring-hook these
are build123d's fillet failures, not the scripts' own guards: the build
fails loudly, which is safe, but the message names a fillet radius rather
than the parameter.

The unguarded SCAD ports thin out quickly under ±25 %: catflap-rpi reaches
0.12 mm with a thinner `wall` and longer `cam`, nailgun-tip 0.09 mm with a
narrower top. That is expected of unguarded constants and is not counted as
a defect; the manifold invariants (I1–I6) held in every one of those runs.

Dissection trays, kerf 0 to 2 mm on all four dissections and the
haberdasher's own record (`tray_kerf.py`, `results/tray-kerf.jsonl`): 45
runs, 2 rejected (haberdasher at kerf 0), 0 crashed, 0 with violations; each
export is the tray plus one solid per tile, with no overlaps and no open
edges. The least walls (0.13–0.39 mm) are the dissection pieces' own acute
corners.

Near-degenerate inputs (`degenerate.py`, `results/degenerate.jsonl`):

| Case | Result |
|---|---|
| bosch-adapter `d` from 0 to 0.01 | D2: non-manifold at 0, most of the part lost at 1e-6 and 1e-5, open mesh at 1e-4 and 3e-4, self-intersecting from 1e-4 up |
| starlock-holders `e = 0`, `1e-7` | identical valid result: the countersink cones overrun the rail, so the epsilon is not needed |
| screw-box-partitions rib `r2` = 0.69, 0.70 (tangent to the 1.4 mm body's top), 0.71 | all valid, closed, one solid: OCCT handles this tangency |
| magnet-tube `wall = 0.001` | valid, closed |
| magnet-tube `flare = 0` | OCCT exception "cone with two identic radii" (I10) |
| nailgun-tip `Txy = 2.5` (zero-width cavity bottom) | valid, closed |
| led-stumps `spacing = 10` (stumps tangent) | 14 solids touching: 6 non-manifold edges in the STL (I5) |
| catflap-rpi `drop_r = 1e-4` | OCCT "offset Error" (I10) |

Not swept, for time: router-bit-rack (the validator alone takes 2 minutes a
run), scale-rails (18 s to build, 770,000 triangles), led-stumps,
machinist-square-mount, magnet-tube, triton-lifter, mixer-stand,
puzzle-tray and express-1m2-stand. The ring-hook sweep was stopped after 8
runs. These are residue: their defaults pass every check, but their
parameter neighbourhoods are unmeasured. The guarded parts (scale-rails,
puzzle-tray, express-1m2-stand, mixer-stand) are the most valuable next
sweep, since their guards claim a range. As-Cut
was not swept: its geometry comes from measurement logs, and its oracle
tests cover it.

## Unconfirmed suspicions

- **U1.** router-bit-rack's intersecting wires: which wires, and why the
  probes miss them (D3's mechanism). Tried: pairwise wire distance (none under
  0.05 mm), `BRepCheck_Wire.SelfIntersect` per wire (none), edge and vertex
  tolerances (at most 2e-7).
- **U2.** triton-lifter reads a 0.003 mm wall at (−12.77, −5.17, 0.002), on
  the gear's heel. It may be a deliberate sharp tooth edge or a sliver
  between the root wedge (`start * 1.001` overlap) and the flank sweep. Not
  inspected.
- **U3.** The ray-thickness metric drops samples whose first hit is within 60
  degrees of grazing; a genuinely thin wall met at a grazing angle would be
  missed. Calibration covers walls met head-on only.

## Coverage

Read in full: AGENTS.md, CLAUDE.md, `~/.claude/python.md`, the threedee rows
of the spare-capacity ledger, `Makefile`, `pyproject.toml`,
`projects/export_part/`, all twelve `projects/*.py` SCAD ports,
`projects/trolley-key/ring_hook.py`, `projects/scale-rails/scale_rails.py`,
and `projects/dissections/tray.py` (build and checks), the two `tiles_fit`
functions. Skimmed: puzzle-tray,
express-1m2-stand and mixer-stand (parameters and guards only). Not reached: the
rest of `projects/haberdasher/geometry.py` and `projects/dissections/cabinet.py`
(the inset and containment maths), `projects/ascut/`
geometry, `tools/geometry_record.py` beyond its role, `tools/bambu/`.

Swept: seven SCAD ports and the dissection trays (see Sweeps). The Pueue
`default` group had 37 tasks queued ahead of this run's sweep task, so it
would not have started within the allowance; the task was removed and the
sweeps run as one background process at `nice`, with 300 thickness samples
per run, which is a deviation from the brief recorded here.
