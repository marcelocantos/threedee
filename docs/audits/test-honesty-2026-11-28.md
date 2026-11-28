# Test honesty, 2026-11-28

Read-only audit of whether a wrong solid, a wrong mesh, or a wrong printer
command can fail a gate. Every finding is by reading. Nothing was built,
installed, or run. Confirming commands are listed at the end and were not
run.

Repository: threedee, branch `filler/audit-all-2026-11-28`, HEAD `796a65d`.
Kind: `tests`. The ledger and the prose docs are separate reports.

## Checklist

In scope: every tracked Python file, the Makefile, `pyproject.toml`,
`hygiene.yaml`, the as-cut fixtures, and the two committed piece documents.
A box is ticked only after the whole file was read.

Excluded as generated, and cited where a finding needs them:
`uv.lock` (searched; no `pytest` entry), `docs/geometry-baseline.json`
(noise object and the router and scale-rail records read),
`docs/geometry-after.json` (header read). README files, `AGENTS.md`,
`CLAUDE.md`, `docs/audits/*.md` before this report, and `bullseye.yaml`
belong to the docs and ledger reports.

- [x] `Makefile`
- [x] `pyproject.toml`
- [x] `hygiene.yaml`
- [x] `projects/ascut/ascut.py`
- [x] `projects/ascut/dovetail.py`
- [x] `projects/ascut/fixtures/dovetail.json`
- [x] `projects/ascut/fixtures/gauge-uncalibrated.json`
- [x] `projects/ascut/fixtures/gauge.json`
- [x] `projects/ascut/frozen_1425.json`
- [x] `projects/ascut/gauge.py`
- [x] `projects/ascut/log.py`
- [x] `projects/ascut/measure.py`
- [x] `projects/ascut/oracle_expect.py`
- [x] `projects/ascut/section_svg.py`
- [x] `projects/ascut/test_ascut_oracle.py`
- [x] `projects/baby_gate_latch.py`
- [x] `projects/bosch_adapter.py`
- [x] `projects/catflap_rpi.py`
- [x] `projects/dissections/cabinet.py`
- [x] `projects/dissections/pieces.json`
- [x] `projects/dissections/test_cabinet.py`
- [x] `projects/dissections/tray.py`
- [x] `projects/export_part/__init__.py`
- [x] `projects/express-1m2-stand/express_1m2_stand.py`
- [x] `projects/haberdasher/geometry.py`
- [x] `projects/haberdasher/haberdasher.py`
- [x] `projects/haberdasher/pieces.json`
- [x] `projects/haberdasher/test_haberdasher.py`
- [x] `projects/led_stumps.py`
- [x] `projects/machinist_square_mount.py`
- [x] `projects/magnet_tube.py`
- [x] `projects/mixer-stand/mixer_stand.py`
- [x] `projects/nailgun_tip.py`
- [x] `projects/puzzle-tray/fuzzy_3mf.py`
- [x] `projects/puzzle-tray/puzzle_tray.py`
- [x] `projects/puzzle-tray/test_fuzzy_3mf.py`
- [x] `projects/rotary_bearing.py`
- [x] `projects/router_bit_rack.py`
- [x] `projects/scale-rails/scale_rails.py`
- [x] `projects/scale-rails/test_scale_rails.py`
- [x] `projects/screw_box_partitions.py`
- [x] `projects/starlock_holders.py`
- [x] `projects/test_catflap_rpi.py`
- [x] `projects/test_router_bit_rack.py`
- [x] `projects/test_triton_lifter.py`
- [x] `projects/triton_lifter.py`
- [x] `projects/trolley-key/ring_hook.py`
- [x] `tools/bambu/creds.py`
- [x] `tools/bambu/flatten.py`
- [x] `tools/bambu/ftp.py`
- [x] `tools/bambu/ip.local.example`
- [x] `tools/bambu/light.py`
- [x] `tools/bambu/monitor.py`
- [x] `tools/bambu/requirements.txt`
- [x] `tools/bambu/send.py`
- [x] `tools/bambu/snap.py`
- [x] `tools/bambu/status.py`
- [x] `tools/bambu/test_flatten.py`
- [x] `tools/bambu/test_reporting.py`
- [x] `tools/bambu/test_send.py`
- [x] `tools/geometry_record.py`
- [x] `tools/test_geometry_record.py`

## Findings

### 1. A wrong exported solid fails the default gate

Severity: high. `make all` and `make bullseye` are the only targets a
normal build runs, and neither runs a test. A script that exits 0 has
passed, whatever solid it wrote.

By reading. [Makefile:9](Makefile) builds stamps and nothing else.
[Makefile:63](Makefile) is `bullseye: all`. There is no `.github/workflows`
in `git ls-files`. [hygiene.yaml:13](hygiene.yaml) sets the correctness
floor at 0. [hygiene.yaml:42](hygiene.yaml) marks `correctness.tests` as
`planned`. [hygiene.yaml:54](hygiene.yaml) marks `correctness.ci` as
`planned` because `.github/workflows` is absent.

`geometry-check` ([Makefile:52](Makefile)) and `ascut-oracle`
([Makefile:57](Makefile)) are real checks and are not dependencies of
`all`. `ascut-oracle` is `python -m pytest`, not `$(UV)`. `pytest` is not
in [pyproject.toml](pyproject.toml) and does not occur in `uv.lock`. The
pinned kernel and the interpreter that runs the as-cut suite can differ.

`geometry-check` rebuilds the 17 scripts in
[tools/geometry_record.py:34](tools/geometry_record.py). As-cut,
haberdasher, the dissection tray, and a removed project are not in that list, so
they are outside both `make all` and the geometry gate.

Smallest change:

```make
ascut-oracle:
	$(UV) python -m pytest projects/ascut/test_ascut_oracle.py -q -p no:cacheprovider -p no:asyncio -W ignore

check: geometry-check ascut-oracle
	$(UV) python -m pytest \
	  projects/test_catflap_rpi.py \
	  projects/test_router_bit_rack.py \
	  projects/test_triton_lifter.py \
	  projects/scale-rails/test_scale_rails.py \
	  projects/dissections/test_cabinet.py \
	  projects/haberdasher/test_haberdasher.py \
	  projects/puzzle-tray/test_fuzzy_3mf.py \
	  tools/bambu/test_flatten.py \
	  tools/bambu/test_send.py \
	  tools/bambu/test_reporting.py \
	  -q -p no:cacheprovider

all: check $(STAMPS) projects/trolley-key/export/.stamp projects/scale-rails/export/.stamp projects/puzzle-tray/export/.stamp projects/express-1m2-stand/export/.stamp projects/mixer-stand/export/.stamp
```

Add `pytest` to the project and refresh `uv.lock` before that target can
pass under `uv run --frozen`. Unrun: `uv add --dev pytest` from the repo
root, then the `make check` line above.

### 2. The default build does not stamp a test module as a finished part

Severity: high. The stamp recipe treats "the interpreter exited 0" as
"this part exported". The three test modules have no `__main__` guard
(search of `projects/test_*.py` found none), so they define tests and
exit 0. The stamp is touched with no mesh from that recipe.

By reading. [Makefile:6](Makefile) is `PROJECTS := $(wildcard projects/*.py)`,
so `projects/test_catflap_rpi.py`, `projects/test_router_bit_rack.py`, and
`projects/test_triton_lifter.py` are stamps. [Makefile:40](Makefile) runs
each one and [Makefile:42](Makefile) touches the stamp.

Smallest change:

```make
PROJECTS := $(filter-out projects/test_%.py,$(wildcard projects/*.py))
```

### 3. Scale-rail meshes fail when the triangle count moves

Severity: high. The only mesh gate that knows these two STLs allows them
to change by hundreds of triangles, ignores area, and was given that
window by the same JSON it checks. The unit test then compares a build
with a second build of itself.

By reading. [docs/geometry-baseline.json:574](docs/geometry-baseline.json)
allows a span of 288 triangles on `scale-rails-plate.stl` and 290 on
`scale-rails-installed.stl`. The note on
[docs/geometry-baseline.json:578](docs/geometry-baseline.json) says all six
ordered samples after the fillet-order change had 772002 installed
triangles and 770698 plate triangles, and that the allowances "retain the
original margins". Those two labels are the only entries in
`mesh_hash_mismatches`
([docs/geometry-baseline.json:563](docs/geometry-baseline.json)).

[tools/geometry_record.py:299](tools/geometry_record.py) takes the unstable
branch: occupancy hash must match, triangle count may move by `span`, mesh
bbox must match exactly. `mesh_area` is stored
([tools/geometry_record.py:113](tools/geometry_record.py)) and never read in
`check`. Occupancy is a 1 mm cell
([tools/geometry_record.py:60](tools/geometry_record.py) and the
`occupancy_mm` field). A dent smaller than a cell, or a few hundred
triangles, passes.

`check` does not rewrite the file. `--out` pointed at the same path would
([tools/geometry_record.py:345](tools/geometry_record.py)). The thresholds
and the values already live in one document, and the span kept is the
pre-refactor margin rather than the zero span the note records.

[projects/scale-rails/test_scale_rails.py:30](projects/scale-rails/test_scale_rails.py)
is `assert samples[0] == samples[1]`. Two deterministically wrong meshes
pass. No Makefile target names this file. It uses `sys.executable` after
dropping `PYTHONPATH` ([test_scale_rails.py:15](projects/scale-rails/test_scale_rails.py)),
so a run outside the pinned environment is a different kernel. `blend`
swallows `ValueError` and still returns a solid, recording the miss in
`unrounded` and printing it
([projects/scale-rails/scale_rails.py:368](projects/scale-rails/scale_rails.py)).
A build with sharp edges exits 0. Nothing in the test reads `unrounded`.

Smallest change: set both spans to 0, and lock the counts the note already
states.

```json
"mesh_triangle_span": {
  "projects/scale-rails/scale_rails.py:scale-rails-plate.stl": 0,
  "projects/scale-rails/scale_rails.py:scale-rails-installed.stl": 0
}
```

```python
EXPECTED = {
    "scale-rails-installed.stl": 772002,
    "scale-rails-plate.stl": 770698,
}
assert samples[0] == samples[1] == EXPECTED
```

In `check`, on the stable branch and on the unstable branch, compare
`mesh_area` the same way the bbox is compared (delta greater than 0
fails). Raise from `blend` when `unrounded` is non-empty instead of
printing it. Wire the test through the `check` target in finding 1, and
invoke the script with `$(UV) python` rather than `sys.executable`.

### 4. The haberdasher hinge is checked between the endpoints

Severity: high. The module says the open path is checked and that the
opposite swing collides. The proof looks at the two ends only. The
printable tray is outside every gate.

By reading. [projects/haberdasher/geometry.py:22](projects/haberdasher/geometry.py)
says both endpoints are proved and "the open path is checked numerically."
[geometry.py:42](projects/haberdasher/geometry.py) says `+1` collides and
`SWING = -1`. `prove` poses `phi = 0` and `phi = SWING * pi`
([geometry.py:341](projects/haberdasher/geometry.py) and
[geometry.py:354](projects/haberdasher/geometry.py)). No loop samples a
value in between, and no test poses `+pi`. `setUpClass` re-runs `prove`,
so a broken endpoint identity does fail the haberdasher and cabinet
suites. An overlap at `phi = -pi/2` does not.

`projects/dissections/tray.py` builds the 3D print. It is not in
`PARTS` and not in `make all`. No test calls `build_print`.

Smallest change, in `projects/haberdasher/test_haberdasher.py`:

```python
def test_mid_swing_stays_disjoint_and_the_opposite_swing_does_not(self):
    model = geometry.construct(1)
    mid = [geometry.pose_vertices(model, -sp.pi / 2)[name] for name in geometry.PIECE_ORDER]
    self.assertTrue(geometry.interior_disjoint(mid))
    opposite = [geometry.pose_vertices(model, sp.pi / 2)[name] for name in geometry.PIECE_ORDER]
    self.assertFalse(geometry.interior_disjoint(opposite))
```

Add `("projects/dissections/tray.py", [])` to `PARTS`, or call
`tray.build_print` from `test_cabinet.py` and assert one valid solid per
piece. Correct the docstring so it names the two endpoints until the
sample exists. Unrun: `uv run --frozen --offline python -m unittest projects.haberdasher.test_haberdasher`.

### 5. The default part set has an expectation that is not its own constructor

Severity: high. Seventeen scripts are the geometry gate's universe. Four
of them have a unit test, and those four are findings 6–8 plus the
scale-rail self-compare. The rest can change shape and still stamp, as
long as the export stays valid enough for `measure` to read a volume.

By reading, these export with no unit test of a dimension: `baby_gate_latch.py`,
`bosch_adapter.py`, `led_stumps.py`, `machinist_square_mount.py`,
`magnet_tube.py`, `nailgun_tip.py`, `rotary_bearing.py`,
`screw_box_partitions.py`, `starlock_holders.py`, `puzzle_tray.py`,
`ring_hook.py`, `express_1m2_stand.py`, `mixer_stand.py`. The geometry
record is a golden of a previous run of the same script. It catches a
kernel drift. It does not say what the part is supposed to be.

Two of them check a stand-in built from the same numbers:

- [projects/mixer-stand/mixer_stand.py:156](projects/mixer-stand/mixer_stand.py)
  places the stand-in tip at `zt = z_contact`, then
  [mixer_stand.py:191](projects/mixer-stand/mixer_stand.py) asserts that
  dropping it 0.1 mm overlaps and lifting it 0.05 mm does not. The seat
  and the tip are the same variable. The checks are `assert`, which
  `python -O` removes. `make` uses `uv run python`, so today's recipe
  keeps them. They are not a test file, and they describe the stand-in,
  which the comment on line 151 says is not the mixer's shape.
- [projects/express-1m2-stand/express_1m2_stand.py:254](projects/express-1m2-stand/express_1m2_stand.py)
  builds the drive from the same parameters as the stand.
  [express_1m2_stand.py:275](projects/express-1m2-stand/express_1m2_stand.py)
  raises if that stand-in overlaps. A shared wrong length moves both and
  still passes. `ivol` uses `.volume` on the boolean
  ([express_1m2_stand.py:269](projects/express-1m2-stand/express_1m2_stand.py));
  a `ShapeList` result would throw rather than pass. That fail-closed
  behaviour is real and untested.

`ring_hook.py` copies STL triangles by hand for the 10-up plate
([projects/trolley-key/ring_hook.py:118](projects/trolley-key/ring_hook.py)).
No test counts `10 * triangle_count` or checks an offset vertex.

`bosch_adapter.py` nudges tangent booleans with `d = 0.001`. No test
counts the resulting solids. `rotary_bearing.py` names `center_hole_diam`
and uses it as a pin radius offset; the solid has no hole of that
diameter, and nothing asserts that.

Smallest change: one frozen expectation per part that is not a restatement
of the constructor. For the mixer, stop using `assert` and compare the
bore to a tip diameter written in the test, not read back from the module
under test. For the express stand, build the drive stand-in in the test
from the measured drive, not from the stand's parameters. For the plate,
after export:

```python
assert plate_count == 10 * single_count
```

### 6. The router-rack volume tolerance is the size of the STEP gap it names

Severity: medium. The test can miss a tenth of a cubic millimetre, about
twenty thousand times the gap already committed between its constant and
the current baseline. It never opens a STEP, and it does not look at the
15° tilt, the 6.625 mm holes, or the grid.

By reading. [projects/test_router_bit_rack.py:12](projects/test_router_bit_rack.py)
freezes `107751.89554136177` with `abs=0.1` on `build_rack().volume`
([test_router_bit_rack.py:22](projects/test_router_bit_rack.py)). The
comment says this is the STEP volume at `09a057d`. `git grep` of that
commit shows the same digits as the STEP volume in
`docs/geometry-baseline.json` and `docs/geometry-after.json` there. The
current baseline, blame `7aa00f6`, is `107751.89554625735`
([docs/geometry-baseline.json:216](docs/geometry-baseline.json)). The
difference is about `4.9e-6` mm³. The test compares the in-memory solid.
`is_valid`, a single solid, and `min.Z ≈ 0` are real checks.

Smallest change:

```python
solid = rack.build_rack()
# Reimport the STEP the geometry record already writes, and compare that.
exported = import_step(step_path)
assert abs(exported.volume - REFERENCE_VOLUME_MM3) < 1e-4
assert abs(solid.volume - REFERENCE_VOLUME_MM3) < 1e-4
```

Keep `1e-4` only after a run shows the round-trip sits inside it. The
committed gap is `4.9e-6`, so `1e-4` is already twenty times that gap
rather than twenty thousand. Add an assertion that a hole axis is tilted
15° and that the hole diameter is 6.625 mm, taken from the test's own
literals, not from `rack`'s constants.

### 7. The catflap bore test sees the frustum, not only its bounding box

Severity: medium. The test rebuilds the bounding box of the cutter the
constructor just created. The cone's top radius never affects that box.

By reading. [projects/catflap_rpi.py:86](projects/catflap_rpi.py) is a cone
with `bottom_radius=10.5 / 2`, `top_radius=7.7 / 2`, height 7, at z=-7.5.
[projects/test_catflap_rpi.py:24](projects/test_catflap_rpi.py) asserts the
AABB is `±10.5/2` and z from -7.5 to -0.5, which is the bottom radius and
the height. A top radius of 10.5, or a cone replaced by a cylinder of
radius 10.5, still passes. The square and the screw z-span restate the
same constructors. The boolean that cuts these tools out of the flap is
not tested. Export runs under `__main__`, so the unit test never writes
the STL.

Smallest change: section the bore at z=-0.5 and assert the section radius
is `7.7 / 2`, and assert the flap solid's volume is smaller than the
uncut flap by the cutter volume within a stated tolerance.

### 8. The Triton sockets are the pockets cut out of the blank

Severity: medium. The test checks the pocket solid's own bounding box
against the formula the constructor uses to build that solid.

By reading. [projects/triton_lifter.py:198](projects/triton_lifter.py)
sets `across_flats = 10 + 0.2` and extrudes
`RegularPolygon(radius=across_flats / sqrt(3), side_count=6)`.
[projects/test_triton_lifter.py:21](projects/test_triton_lifter.py) expects
flats `10.2` and corners `2 * 10.2 / sqrt(3)`, which is that identity.
The round socket expects diameter 10.4 the same way. Nothing subtracts
either socket from the gear blank, and `bevel_gear` has no test. Tooth
count, bore, and the 45° cone are unchecked. `_assemble` runs only under
`__main__`.

Smallest change: build the blank and the blank-minus-socket, and assert
the volume drop equals the socket volume within `1e-6` relative, and that
a point at the hex centre is outside the finished solid. Assert
`bevel_gear(..., tooth_number=20)` has 20 teeth by a count the test
computes from the mesh, not from the argument it passed in.

### 10. Kerf fit uses the kerf it was given

Severity: medium. Both copies of `tiles_fit` accept a vertex that is
inside the pocket but closer than the kerf, down to 98% of the kerf. The
tests that reject a bad kerf use a kerf large enough to collapse the
inset, which returns `False` on `ValueError` before the slack is involved.

By reading. [projects/haberdasher/geometry.py:614](projects/haberdasher/geometry.py)
and [projects/dissections/cabinet.py:626](projects/dissections/cabinet.py)
use `kerf_mm * 0.98`. The oversized-kerf tests
([test_haberdasher.py:144](projects/haberdasher/test_haberdasher.py),
[test_cabinet.py:282](projects/dissections/test_cabinet.py)) drive the
inset into failure. A clearance of `0.99 * kerf` is untested and would
return true.

Smallest change: compare with `kerf_mm`, not `kerf_mm * 0.98`. Add a
pocket fixture whose nearest vertex sits at `0.99 * kerf_mm` and assert
`tiles_fit` is false, and one at `1.01 * kerf_mm` that stays true.

### 11. A no-op collision check fails the concave translation test

Severity: medium. One cabinet test calls the predicate and does not
assert a result. An empty moving ring is defined to be clear.

By reading. [projects/dissections/test_cabinet.py:143](projects/dissections/test_cabinet.py)
calls `cabinet._segment_clear(...)` and does not assert. A function that
returns immediately passes. The test above it is honest: it computes an
independent intersection area and expects `RuntimeError` when that area
is positive ([test_cabinet.py:136](projects/dissections/test_cabinet.py)).

[projects/dissections/cabinet.py:266](projects/dissections/cabinet.py)
returns when the moving ring is empty, before any obstacle is considered.
The half-turn path does not have this short-circuit. The half-turn tests
do reject a pivot inside an obstacle and a tangent disk.

`_segment_clear` sweeps triangles, not the convex hull of a concave
piece, which is why the gift-wrap oracle cannot decide the notch case.
The notch case still needs an assertion that can fail.

Smallest change:

```python
def test_concave_piece_does_not_fill_its_notch_when_translated(self):
    before = _ring([(0, 0), (6, 0), (6, 6), (5, 6), (5, 1), (1, 1), (1, 6), (0, 6)])
    after = [(x + 1, y) for x, y in before]
    notch = _ring([(3, 2), (4, 2), (4, 3), (3, 3)])
    cabinet._segment_clear(before, after, 0, [notch])  # the wall misses the notch
    blocking = _ring([(6.2, 2), (6.8, 2), (6.8, 3), (6.2, 3)])
    with self.assertRaisesRegex(RuntimeError, "translation overlaps"):
        cabinet._segment_clear(before, after, 0, [blocking])

def test_empty_moving_ring_is_not_treated_as_clear(self):
    obstacle = _ring([(0, 0), (1, 0), (1, 1), (0, 1)])
    with self.assertRaisesRegex(RuntimeError, "empty moving ring"):
        cabinet._segment_clear([], [], 0, [obstacle])
```

And replace the early `return` with `raise RuntimeError("empty moving ring")`.
Unrun: `uv run --frozen --offline python -m unittest projects.dissections.test_cabinet`.

### 12. The as-cut frozen file is a second copy of the writer, except where a literal bites

Severity: medium. The suite is the strongest in the repo, and one of its
headline comparisons cannot see a writer that changes both copies
together. The female solid has no independent integral. The mesh check is
a bounding box.

By reading. [projects/ascut/test_ascut_oracle.py:69](projects/ascut/test_ascut_oracle.py)
calls `oracle_expect.prove()` and asserts the frozen JSON equals
`oracle_expect.payload()`. Those two are the same generator and a file it
wrote. The literals that follow are independent and do bite: `57/4`,
`15`, `1/25`, `1/50`, flank gap `127/2500`, datum `0`. The fixture log
test compares the fixture to that same frozen object, then checks a few
fields again. Planted 15° and sign mutants are real
([test_ascut_oracle.py:167](projects/ascut/test_ascut_oracle.py)). The male
volume integral is real and tight (`abs=1e-7`)
([test_ascut_oracle.py:366](projects/ascut/test_ascut_oracle.py)). The
female volume is not in that integral. Publish rollback, refusal before
any file is written, mode preservation, wrapped angles, and NaN/inf
refusal are real.

[projects/ascut/measure.py:21](projects/ascut/measure.py) sets
`STL_TOL_MM = 0.05`. `mesh_agrees` compares three bbox sizes only
([measure.py:180](projects/ascut/measure.py)). A mesh with the same box
and a different surface passes. Angle and millimetre tolerances on the
mate are `1e-4`.

[test_ascut_oracle.py:442](projects/ascut/test_ascut_oracle.py) asserts
`Rational(57, 4) + Rational(1, 100) == Rational(713, 50)`. It does not
import the product. [test_ascut_oracle.py:424](projects/ascut/test_ascut_oracle.py)
builds an SVG from a dict the test wrote and reads those numbers back.
That checks the writer. It does not check a measurement.

`make ascut-oracle` is the system `python -m pytest` (finding 1).

Smallest change: keep the literal asserts, and add a female integral next
to the male one (the complement of the male prism, or the measured void).
Point `mesh_agrees` at a triangle-hash or a volume, not only the box.
Delete `test_fourteen_point_two_six_is_the_band_edge` or make it assert
the product's band edge equals `Rational(713, 50)`. Run the oracle under
`$(UV)`.

### 13. A Bambu fake can fail the way the printer fails

Severity: medium. The offline file checks are honest. The MQTT stand-in
cannot refuse a connection, a certificate, or a publish, and two send
paths that skip the M620 gate have no test.

By reading. [tools/bambu/test_reporting.py:31](tools/bambu/test_reporting.py)
`connect` is a no-op, `publish` returns `rc=0`, and `loop_start` calls
`on_connect` then every canned report before the product blocks.
`time.sleep` jumps the fake clock by the requested seconds. TLS methods
do nothing. A refused login, a dropped publish, and a report that arrives
after the timeout are invisible.

The flatten and send file tests run the real scripts on synthetic trees
and do bite: missing `M620`, a commented load, a lookalike plate name, an
include cycle, plate 1 absent. Those are the honest part.

[tools/bambu/send.py:77](tools/bambu/send.py) `--force` sends when the
M620 check failed. [send.py:87](tools/bambu/send.py) a path that is not a
local file skips the check and continues into MQTT. Neither branch is in
`test_send.py`, which covers `--check` only. The project-file ACK wait is
untested.

[tools/bambu/flatten.py:50](tools/bambu/flatten.py) `except Exception:
continue` drops a corrupt JSON. A later file with the same `name` can be
chosen through `by_name`. No test plants a broken file beside a good one.

[tools/bambu/monitor.py:127](tools/bambu/monitor.py) republishes `pushall`
when no report has arrived after 30 s. The timeout cases pass
`--max-hours 0.001` ([test_reporting.py:152](tools/bambu/test_reporting.py)),
which is under 30 s, and no test asserts a second publish.

[tools/bambu/status.py:77](tools/bambu/status.py) returns 0 whenever `got`
is non-empty. The test locks that, including "report without AMS" returns
0 ([test_reporting.py:92](tools/bambu/test_reporting.py)). That is a
contract, not a hole. The hole is that the fake never fails the transport
under it.

`ftp.py` and `snap.py` have no tests. `creds.py` reads
`~/Library/.../BambuStudio.conf` and `ip.local` at import. Tests inject a
fake module. The loader's missing-file, multiple-code, and `ip=` parsing
are untested. `ip.local.example` is a one-line address and a comment.
`requirements.txt` is `paho-mqtt>=2.0`, which is not the frozen `uv.lock`
the rest of the repo uses.

[tools/bambu/light.py:72](tools/bambu/light.py) returns success from the
ACK `result`, and the tests cover a missing ACK, a failed `ledctrl`, and
a success that belongs to another command. They always see `rc=0`.

Smallest change: give the fake a `connect_rc` and a `publish_rc`, and a
test for each non-zero value. Add send tests:

```python
def test_force_is_the_only_way_past_a_missing_load(tmp_path):
    path = tmp_path / "job.gcode"
    path.write_text("; no load\n")
    assert send.main([str(path), "--ams-tray", "0", "--check"]) == 1

def test_a_missing_local_file_does_not_reach_mqtt(monkeypatch):
    def explode(*_a, **_k):
        raise AssertionError("MQTT was reached")
    monkeypatch.setattr(send, "check_file", explode)  # not used on the skip path
    # Importing creds and constructing Client must not happen.
    with pytest.raises(SystemExit):
        send.main(["not-a-file.gcode", "--ams-tray", "0"])
```

The second test is the desired behaviour: a non-local path should exit
before MQTT. Today [send.py:87](tools/bambu/send.py) prints a note and
continues, so this test would fail until that branch returns 1. That is
the honest fix. Plant one corrupt JSON next to a valid preset of the same
name and assert `load_index` raises.

### 14. The fuzzy-skin test observes a failing slicer

Severity: medium. The modifier rewrite and the rollback are honest. The
slicer stand-in cannot fail.

By reading. [projects/puzzle-tray/fuzzy_3mf.py:60](projects/puzzle-tray/fuzzy_3mf.py)
calls `subprocess.run(..., check=True)`. The test replaces `subprocess.run`
with a function that returns `None` and never reads `check`
([test_fuzzy_3mf.py:55](projects/puzzle-tray/test_fuzzy_3mf.py)). A missing
`puzzle-tray.stl`, a non-zero slicer status, and a slicer that writes
nothing are invisible. The missing-modifier test does keep the previous
project bytes ([test_fuzzy_3mf.py:139](projects/puzzle-tray/test_fuzzy_3mf.py)),
which is a real rollback check for that one failure.

`make`'s fuzzy target depends on the tray stamp
([Makefile:27](Makefile)), so a full build has the STLs. The unit test
does not, and the target is not part of `all`.

Smallest change:

```python
def slicer(command, **kwargs):
    if kwargs.get("check"):
        raise subprocess.CalledProcessError(1, command)
```

Assert the existing project is unchanged. Assert a missing tray STL exits
before `subprocess.run` is called.

### 15. `make bullseye` does not call a dirty tree a passed invariant

Severity: low. The recipe already says the dirty-tree message is a
warning and exits 0. The wording still says the invariants passed. The
recipe did not check any.

By reading. [Makefile:64](Makefile) looks at `git status` and
[Makefile:71](Makefile) prints "Warning only — invariants still pass
(exit 0)." The only prerequisite is `all` (finding 1 and finding 2).

Smallest change: print "export stamps are up to date; dirty tree not
checked" and depend on the `check` target from finding 1.

### 16. `docs/geometry-after.json` is an input to a gate, or it is not in the tree as one

Severity: low. The file is an archived comparison. No test and no
Makefile target reads it. The scale-rail note points at it as the source
of the retained triangle margins (finding 3). A reader can treat it as a
second oracle. It is not.

By reading. `git ls-files` tracks it. `rg` over `*.py`, the Makefile, and
`hygiene.yaml` finds no reference. The header calls it an independent
comparison. Nothing loads that JSON.

Smallest change: either delete it from the gate's story (leave the file,
say in its header "not read by make"), or make `geometry-check` compare
the two documents' part sets and fail if a tolerance exists only as a
leftover margin. Do not keep it as an unread second baseline.

### 17. The committed dissection poses are part of the check

Severity: medium. The test named for the committed document compares
citations, piece ids, exact areas, and exact endpoint rings. The stop
rings are most of `pieces.json` and are not in that comparison. A moved
intermediate pose stays green. The endpoint partition is a real
independent check and is not this finding.

By reading. [projects/dissections/test_cabinet.py:240](projects/dissections/test_cabinet.py)
through line 254 compares `citation`, piece ids, `area.exact`, and
`start_exact` / `end_exact`. It does not mention `stops`, `samples`,
`print`, or the float rings. [test_cabinet.py:269](projects/dissections/test_cabinet.py)
asserts that `samples` contains 0 and 1, not that the list equals the
stop parameters.

The file has four dissections. Haberdasher has no stops. Perigal's `q2`
and `q4` are half-turns (`turn` is `pi` at
[pieces.json:1179](projects/dissections/pieces.json) and
[pieces.json:2621](projects/dissections/pieces.json)); one stop on each
carries `turn: "pi"` (lines 1607 and 3269). Greek cross pieces are
`wide` 9/4, `long` 7/4, `bar` 3/4, `tip` 1/4, summing to the stated area
5, all with `turn` 0. Rectangle pieces are `base` 24, `low` 6, `high` 6,
summing to 36, all with `turn` 0. `tip` does not move: its start and end
exact rings are the same triangle. Deleting a half-turn stop, or editing
any intermediate ring, leaves both tests green. Many samples repeat one
ring and then jump; nothing asserts that a step is a rigid motion of the
previous ring.

Smallest change, beside the existing endpoint asserts:

```python
self.assertEqual(self.stored, self.fresh)
```

That fails a drifted stop. It is still the generator against a file it
wrote. Add one check that does not read `stops`: for each piece whose
`turn` is `pi`, rotate `start_exact` by half a turn in the test and
assert that ring equals `end_exact`.

## Ranked untested paths

Silent failure, worst first. "Silent" means the default `make all` still
exits 0.

1. Scale-rail fillets, lattice, and slots. Hundreds of triangles or a
   sub-cell dent pass the mesh gate. `blend` can export sharp edges.
   The unit test compares a run with itself. Finding 3.
2. Bosch tangent booleans (`d = 0.001`) and the other make-path parts
   with no dimension test: latch, nailgun tip, bearings (no centre
   hole), starlock (`e = 0.001`), screw-box, magnet tube, LED stumps,
   square mount, puzzle-tray hook and hollow, ring-hook plate copy.
   Finding 5. A golden volume would catch a kernel change and still
   miss a wrong intended dimension.
3. Haberdasher poses between the endpoints, the opposite swing, and the
   printable tray solid. Finding 4.
4. Triton bevel and the subtraction of the sockets. Finding 8.
6. Bambu send `--force`, the non-local skip, monitor republish, FTP, and
   the camera snap. Finding 13. These talk to a printer. A test that
   reaches the network would violate the offline rule; the honest test
   is a fake that can fail, plus an early return before any socket.
7. Express and mixer stand-in checks. They do fire under `uv run python`
   and they fail the script when the stand-in disagrees. They do not
   fire under `python -O`, and the stand-in is not the device. Finding 5.
8. Catflap assembly after the cutters are subtracted. Finding 7.
9. As-cut female volume and STL surface, as opposed to its box.
   Finding 12.
10. Fuzzy slicer status and a missing tray STL. Finding 14.
11. Intermediate dissection poses in `pieces.json`. Endpoints and exact
    areas are checked. A wrong stop ring is not. Finding 17.

## What already fails when the product is wrong

- Cabinet overlap, translation, and containment against an independent
  rational clipper and gift wrap, including a planted overlap that must
  raise. Degenerate rings, repeated vertices, kerf collapse, and a tile
  edge that leaves a concave pocket.
- Haberdasher endpoint areas against the handwritten `CANONICAL` radicals,
  exact rectangle insets, and a symbolic near-parallel gap. `pieces.json`
  stores those same area strings (`red`, `blue`, `orange`, `green` at
  the end of the file). The comparison is the generator against a second
  copy of the formula, and `prove()` still raises if the identity fails.
- As-cut STEP round-trip against sympy, planted nominal and sign mutants,
  the male volume integral at `1e-7` mm³, citation refusal, and publish
  rollback.
- `tools/test_geometry_record.py`: an independent Gram-area oracle, and
  rejection of collinear, zero-edge, thin (`2**-20`), NaN, inf,
  truncated, and empty STLs. Hash stability under reorder and a header
  change. The `check()` test patches `measure`, so it does not run CAD;
  it does show that a volume delta inside an unstable part's own
  tolerance passes, and the same delta on a stable part fails.
- Router `is_valid`, one solid, and `min.Z ≈ 0`.
- Bambu flatten and `--check` on synthetic presets, including the
  comment and lookalike cases. Status returning 0 on a print report
  with no AMS is locked on purpose. Light ignores an ACK that is not a
  `ledctrl` result. Monitor's deadline is not a finished print, and the
  timestamp test uses the zone at that instant.
- Fuzzy 3MF: missing AMS leaves no file, a rebuild keeps the previous
  mode on POSIX, and a missing modifier restores the old bytes.

## Coverage

Read in full: every ticked file above, including
`projects/dissections/pieces.json`. The tests-kind checklist is complete.

Read in part, on purpose, because they are generated: `uv.lock` (no
`pytest` hit), `docs/geometry-baseline.json` (router STEP volume, the
two scale-rail STL records, the `noise` object), `docs/geometry-after.json`
(header only, to see whether a gate reads it).

Not read for this kind: README files, `AGENTS.md`, `CLAUDE.md`, the three
older audits, `bullseye.yaml`. They are the next two reports.

## Appendix

### `Makefile`

Exports every `projects/*.py` plus five subdirectory parts by touching a
stamp. `geometry-check` and `ascut-oracle` are optional. `bullseye`
depends on `all` and cannot fail a dirty tree. Findings 1, 2, 15.

### `pyproject.toml`

Pins `build123d==0.13.0` and Python `>=3.11,<3.15`. No test dependency.
Finding 1.

### `hygiene.yaml`

Declares the correctness floor at 0 and tests and CI as planned. Matches
the Makefile. Finding 1. Not a gate.

### `projects/ascut/ascut.py`

CLI that loads a log, exports the mate and the gauge, and publishes by
replacing into the destination. Tests cover refusal, rollback, and a
clean export the oracle accepts. The live path is the system-python
target in finding 1.

### `projects/ascut/dovetail.py`

Builds the male and female from the log. The male volume test is an
independent integral. The female has none. Finding 12.

### `projects/ascut/fixtures/dovetail.json`

Video and model fields the tests compare to the frozen literals
(`57/4`, `15`, `1/25`, `1/50`). Those asserts bite.

### `projects/ascut/fixtures/gauge.json`

Calibrated synthetic gauge. The test checks the export uses the
calibrated thickness, not the nominal label. Nothing found beyond
finding 12's mesh box.

### `projects/ascut/fixtures/gauge-uncalibrated.json`

Refused before export. The refusal tests are honest.

### `projects/ascut/frozen_1425.json`

Committed payload compared to `oracle_expect.payload()` plus the
literals in finding 12. Sixty-seven lines, read in full.

### `projects/ascut/gauge.py`

Exports the gauge solid from the calibration. Tests refuse an
uncalibrated gauge, a collapsed gauge, and wrapped flank angles before
the kernel. Nothing found beyond the shared STL tolerance.

### `projects/ascut/log.py`

Refuses a stale nominal, a value outside the uncertainty, an in-band
value that is not the reading, and an uncalibrated gauge. Those tests
are honest.

### `projects/ascut/measure.py`

Reimports STEP and STL. Mate tolerances are `1e-4`. STL agreement is
the bounding box at 0.05 mm. Finding 12.

### `projects/ascut/oracle_expect.py`

Sympy referent with no build123d. `prove()` and `payload()` are the
writer the frozen file is compared to. The extra literals in the test
are what make that comparison bite. Finding 12.

### `projects/ascut/section_svg.py`

Writes the section drawing. The test rounds-trips a dict it built.
Honest for the writer, not for a measurement. Finding 12.

### `projects/ascut/test_ascut_oracle.py`

The cases named in finding 12. `test_fourteen_point_two_six_is_the_band_edge`
cannot fail when the product is wrong.

### `projects/baby_gate_latch.py`

BuildPart latch, exported at import. In `PARTS`. No unit test.
Finding 5.

### `projects/bosch_adapter.py`

Tangent booleans nudged by a thousandth. In `PARTS`. No unit test.
Finding 5.

### `projects/catflap_rpi.py`

Flap, bore, and recess. Export under `__main__`. The test restates
cutter AABBs. Finding 7.

### `projects/dissections/cabinet.py`

Exact schedule, sweep, and kerf fit for the cabinet document. Tests are
mostly independent. Holes: empty ring, 2% kerf slack, and one no-op
assertion. Findings 10 and 11. The area guard that multiplies and
divides by 2 is redundant, not a test-honesty defect.

### `projects/dissections/pieces.json`

6273 lines, read in full. Schema `dissection-cabinet/1`. Four records:
haberdasher (hinged, no stops), perigal (area 25, `q2` and `q4` half-turns),
greek cross (area 5, four unequal pieces), 9×4 rectangle (area 36, three
pieces). Print kerf is 0.35 mm on every record. The test locks endpoints
and exact areas, not the stop rings. Finding 17.

### `projects/dissections/test_cabinet.py`

Independent clipper, gift wrap, canonical areas, half-turn disk,
containment, and an edge that leaves a concave pocket. Findings 10 and
11 are the gaps. `test_haberdasher_areas_stay_canonical` compares stored
exact strings to a handwritten radical dict.

### `projects/dissections/tray.py`

3D printable tray. No test and not in `PARTS`. Finding 4.

### `projects/export_part/__init__.py`

STL/STEP/preview wrappers. `preview` swallows `ImportError` only.
No unit test of the wrappers. A caller that fails to export still fails
the process. Nothing found that hides a bad solid.

### `projects/express-1m2-stand/express_1m2_stand.py`

Stand plus a stand-in built from the same parameters, with clash and
bed checks that raise `ValueError`. In `PARTS`. No unit test.
Finding 5.

### `projects/haberdasher/geometry.py`

Exact Dudeney construction, endpoint proof, kerf fit with 2% slack.
The open-path sentence is not implemented. Findings 4 and 10.

### `projects/haberdasher/haberdasher.py`

Writes the piece document and the proof. Tested through the JSON
comparison and `prove()`. Nothing found beyond findings 4 and 10.

### `projects/haberdasher/pieces.json`

One dissection, chain red-blue-orange-green, swing -1, hinges D, E, K,
print block at side 80 mm and kerf 0.35 mm. Area exact strings match
the `CANONICAL` dict the cabinet test compares. Read in full (382
lines). The floats are the generator's, not an independent measurement.

### `projects/haberdasher/test_haberdasher.py`

Exact insets, degenerate distances, committed JSON versus `prove()`,
both pockets after kerf, oversized kerf. Does not sample the swing.
Findings 4 and 10.

### `projects/led_stumps.py`

Cylinders, exported at import, in `PARTS`. No test of count, hole
diameter, or height. Finding 5.

### `projects/machinist_square_mount.py`

BuildPart mount, in `PARTS`. No unit test. A bare `Align.MIN` on a
`Box` is the cube convention. Finding 5.

### `projects/magnet_tube.py`

Tube exported at import, in `PARTS`. No unit test. Finding 5.

### `projects/mixer-stand/mixer_stand.py`

Stand, stand-in seated at `z_contact`, `assert` checks. In `PARTS`.
Finding 5.

### `projects/nailgun_tip.py`

BuildPart tip, exported at import, in `PARTS`. No unit test.
Finding 5.

### `projects/puzzle-tray/fuzzy_3mf.py`

Flattens presets, runs Bambu Studio, rewrites the modifier, drops a
stale slice. `check=True` is real. Finding 14.

### `projects/puzzle-tray/puzzle_tray.py`

Tray with import-time hook and fit checks that raise `ValueError`.
In `PARTS`. No unit test of those inequalities. Finding 5.

### `projects/puzzle-tray/test_fuzzy_3mf.py`

AMS required, preset flatten, mode preserved, missing modifier rolls
back. The slicer fake cannot fail. Finding 14.

### `projects/rotary_bearing.py`

BuildPart bearing. `center_hole_diam` does not cut a hole. In `PARTS`.
No unit test. Finding 5.

### `projects/router_bit_rack.py`

`build_rack` splits on `Plane.XY` and keeps the top. Export under
`__main__`. Finding 6.

### `projects/scale-rails/scale_rails.py`

Rails, plate, fillets. `blend` records a miss and continues.
Deterministic edge order is claimed via traversal. Finding 3.

### `projects/scale-rails/test_scale_rails.py`

Two subprocess builds, equal triangle counts, no expected number.
Finding 3.

### `projects/screw_box_partitions.py`

Partitions exported at import, in `PARTS`. No unit test. Finding 5.

### `projects/starlock_holders.py`

Holders with a thousandth nudge, exported at import, in `PARTS`.
No unit test. Finding 5.

### `projects/test_catflap_rpi.py`

One AABB test. Also a `make all` stamp (finding 2). Finding 7.

### `projects/test_router_bit_rack.py`

Validity, one solid, z ≥ 0, loose volume. Also a stamp. Finding 6.

### `projects/test_triton_lifter.py`

Two AABB identities. Also a stamp. Finding 8.

### `projects/triton_lifter.py`

Hex and round sockets, bevel gear, assembly under `__main__`.
Finding 8.

### `projects/trolley-key/ring_hook.py`

Single key plus a hand-copied 10-up STL. In `PARTS` via the Makefile's
own recipe. No test of the copy. Finding 5.

### `tools/bambu/creds.py`

Loads the Studio config and `ip.local` at import. Tests never call it.
Finding 13.

### `tools/bambu/flatten.py`

Preset inheritance, include cycles, `M620` detection. Corrupt JSON is
skipped. Finding 13. The cycle and comment tests are honest.

### `tools/bambu/ftp.py`

No test. Finding 13.

### `tools/bambu/ip.local.example`

A comment and one address. Not a secret. The real `ip.local` is
gitignored. Nothing found.

### `tools/bambu/light.py`

Success is the ACK result, not the publish rc. Tests cover the ACK
cases and always see rc 0. Finding 13.

### `tools/bambu/monitor.py`

Holds a terminal state, treats the deadline as failure, republishes
`pushall` after 30 s without a report. The republish is unasserted.
Finding 13.

### `tools/bambu/requirements.txt`

`paho-mqtt>=2.0` only. Not frozen with the kernel. Finding 13.

### `tools/bambu/send.py`

`--check` is tested. `--force` and a non-local path are not.
Finding 13.

### `tools/bambu/snap.py`

No test. Finding 13.

### `tools/bambu/status.py`

Exit 0 when any print report arrived. The test locks the no-AMS case.
Finding 13.

### `tools/bambu/test_flatten.py`

Offline CLI on a synthetic preset tree. Honest for the cases it names.
Does not plant a corrupt JSON. Finding 13.

### `tools/bambu/test_reporting.py`

Fake MQTT, fake creds, fake clock. Honest about report contents and
ACK shape. Finding 13.

### `tools/bambu/test_send.py`

Offline `--check` only. Finding 13.

### `tools/geometry_record.py`

Measures the 17 `PARTS` twice when writing, once when checking.
Per-artifact STEP tolerances, exact mesh hash for stable STLs, occupancy
and a triangle span for the two scale-rail meshes. Ignores `mesh_area`,
raw hash, and Python version. build123d version mismatch fails.
Findings 1 and 3.

### `tools/test_geometry_record.py`

Gram-area oracle and degenerate STL rejection, plus the per-artifact
tolerance split. `measure` is patched, so this file is not a CAD run.
That split is honest. The CAD run is the second line of `geometry-check`,
which `make all` does not call.

## Confirm, unrun

```bash
uv run --frozen --offline python tools/geometry_record.py --check docs/geometry-baseline.json
uv run --frozen --offline python -m pytest \
  projects/test_catflap_rpi.py projects/test_router_bit_rack.py \
  projects/test_triton_lifter.py projects/scale-rails/test_scale_rails.py \
  projects/dissections/test_cabinet.py projects/haberdasher/test_haberdasher.py \
  projects/(removed) projects/puzzle-tray/test_fuzzy_3mf.py \
  projects/ascut/test_ascut_oracle.py tools/bambu/test_flatten.py \
  tools/bambu/test_send.py tools/bambu/test_reporting.py \
  tools/test_geometry_record.py -q -p no:cacheprovider
```

The second command needs `pytest` on the interpreter. It is not in
`uv.lock` today, so `uv run --frozen` will not provide it until finding 1's
lock update. `make ascut-oracle` would ask the system Python instead.
