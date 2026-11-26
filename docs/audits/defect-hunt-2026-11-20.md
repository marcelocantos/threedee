# Defect hunt, 2026-11-26

This is the second hunt. The brief asks for this filename; the 2026-11-20
report lives on `filler/defect-hunt-2026-11-20` at `9eff518` and is not this
file. Base is local `master` `09a057de8dd2adfd5598414e8065e598543d71e3`
("Deterministic scale-rail fillets; light.py fails on a rejected command
(🎯T29)"). Product code was not modified. Repros used temporary directories,
a fake MQTT client, and a local FTP socket. No printer, no home-directory
Bambu presets, and `tools/bambu/creds.py` was not opened.

The first hunt's fixes were re-checked only where a new case could show the
fix does not hold. Held-FAILED in `monitor.py` still returns 1. A `ledctrl`
result of `failed` still returns 1. Those are not repeated below.

Not re-raised, by the owner's list: the magnet-tube wall, the nailgun tip
shift, symlinked As-Cut outputs, `ValueError` exit codes, 🎯T28 (matplotlib
previews), 🎯T30 (bosch-adapter snap tab), 🎯T31 (rotary-bearing ring ledge).

## Confirmed defects

### The catflap camera bore and square sit on the frame the screws use

Severity: high. The exported solid subtracts a bore and a recess that are
not the holes the OpenSCAD frame describes, so the printed camera opening
and the screw holes do not belong to the same feature. The first hunt
measured this and no later commit changed `projects/catflap_rpi.py`.

`Cone` and `Box` default to a centered solid. OpenSCAD's `cylinder` starts
at z = 0, and its `cube` sits on the minimum corner. The bore is placed
with `Pos(0, 0, -7.5)` and no align, so it spans local z −11 to −4 instead
of −7.5 to −0.5, a shift of half its height (3.5 mm). The square recess
placed at `Pos(0, 0, -3.5)` spans x and y −4.5 to 4.5 and z −4 to −3,
instead of x and y 0 to 9 and z −3.5 to −2.5. The camera screws in the same
`Rot(0, 90, 0)` block use `align=CENTER_MIN` and span local z −9 to −1, so
they do not follow the bore.

File: `projects/catflap_rpi.py` lines 84–89. Screws at lines 92–95.

```python
from build123d import Align, Box, Cone, Cylinder, Pos
CYL = (Align.CENTER, Align.CENTER, Align.MIN)
MIN = (Align.MIN, Align.MIN, Align.MIN)
bore = Pos(0, 0, -7.5) * Cone(bottom_radius=10.5 / 2, top_radius=7.7 / 2, height=7)
bore_ok = Pos(0, 0, -7.5) * Cone(bottom_radius=10.5 / 2, top_radius=7.7 / 2, height=7, align=CYL)
square = Pos(0, 0, -3.5) * Box(9, 9, 1)
square_ok = Pos(0, 0, -3.5) * Box(9, 9, 1, align=MIN)
# measured: bore z [-11, -4], bore_ok z [-7.5, -0.5]
# square xyz [-4.5, 4.5] × [-4.5, 4.5] × [-4, -3]
# square_ok xyz [0, 9] × [0, 9] × [-3.5, -2.5]
```

Smallest fix: pass `align=CENTER_MIN` on that `Cone` and `align=(Align.MIN,) * 3` on that `Box`.

### The lifter's hex socket is the 10 mm size written next to it

Severity: high. The hole is cut 9.827 mm across the flats. A 10 mm hex does
not enter. The round socket in the same script is bored 10.4 mm for the
same nominal 10 (`radius=(10 + 0.4) / 2`), so the 10 mm figure is the
driver size and the adjustment beside it is clearance.

`10 * (2 / sqrt(3))` is the across-corners of a 10 mm hex. The script
subtracts 0.2 mm from that diagonal and then halves it for
`RegularPolygon`'s vertex radius. The sketch's bounding box is 11.347 mm
across the corners and 9.827 mm across the flats. Clearance subtracted on
the diagonal shrinks the flats by 0.173 mm.

File: `projects/triton_lifter.py` lines 203–206. Round socket at lines 207–209.

```python
from build123d import RegularPolygon
hexagon = RegularPolygon(radius=(10 * (2 / 3 ** 0.5) - 0.2) / 2, side_count=6)
box = hexagon.bounding_box()
# span x 11.347 mm (corners), span y 9.827 mm (flats), six vertices at r 5.6735
```

Smallest fix: take clearance on the across-flats, then convert,
`radius = (10 + clearance) / sqrt(3)`. A zero clearance is `10 / sqrt(3)`.

### A flattened profile is accepted only when its start gcode runs an AMS load

Severity: high. `has_ams_start` is the check added so a generic start
sequence cannot slice a file that moves with an empty toolhead. A start
gcode whose only `M620 S[` is inside a comment, and a string that merely
contains that substring, both pass. `flatten.main` then returns 0 and
writes `machine.json`. `fuzzy_3mf.py` uses the same helper before it calls
Bambu Studio. `send.py` already rejects a comment; this gate does not.

File: `tools/bambu/flatten.py` lines 83–86, and the success return at lines 154–157.

```python
import json
from pathlib import Path
import importlib.util
spec = importlib.util.spec_from_file_location("flatten", "tools/bambu/flatten.py")
flatten = importlib.util.module_from_spec(spec); spec.loader.exec_module(flatten)
root = Path("/tmp/presets"); out = Path("/tmp/flat-out")
start = "; note only: M620 S[initial_no_support_extruder]A\nG28\n"
for rel, data in {
    "machine/main.json": {"name": "Printer", "machine_start_gcode": start},
    "process/main.json": {"name": "Process"},
    "filament/main.json": {"name": "Filament"},
}.items():
    path = root / rel; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(data))
code = flatten.main(["--presets", str(root), "--out-dir", str(out),
    "--machine", "Printer", "--process", "Process", "--filament", "Filament"])
# code == 0, and has_ams_start is also true for "prefix M620 S[oops"
```

Smallest fix: require an uncommented line whose first token is `M620` and
whose second token starts with `S[`, the same split `send.has_ams_load`
uses, and require the extruder template in that token.

### The router-bit rack exports a valid solid

Severity: medium. The shipped solid fails `is_valid`. The STL meshed from
it is closed (120,582 triangles, 0 boundary edges, 0 edges shared by more
than two triangles), so a slicer can take today's mesh. The STEP is an
invalid BREP, the script never asks, and `tools/geometry_record.py` `check`
(lines 256–332) compares volume, bbox, face count and mesh hash, not
`is_valid`. A later boolean or another mesher has no solid to trust.
`slot_tilt = 0` on the same construction is valid. A 1×1 grid with the same
tilt, fuse and clip is valid at 0° and at 15°, so this is not one tilted
hole. The intersecting wires were not identified.

File: `projects/router_bit_rack.py` line 13 (`slot_tilt = 15`) and the clip
and export at lines 112–120.

Pueue group `defect-hunt`, task 1941: the shipped script with export
stubbed, then the same file with only `slot_tilt = 15` changed to `0`.

```text
slot_tilt=15 is_valid=False volume=107751.896
slot_tilt=0  is_valid=True  volume=107967.039
```

A second run wrote `/tmp/router-bit-rack-hunt.stl` and counted edges as above.

Smallest fix: refuse to export when `not result.is_valid`. The geometric
repair is still open. Tilt 0 is valid; clipping each tilted cylinder flat
before the big fuse is the candidate, and it needs this check to confirm.

### `--check` certifies the plate the printer is told to run

Severity: medium. The print command always sends `Metadata/plate_1.gcode`
(`tools/bambu/send.py` line 103). `plate_gcode_text` keeps the first zip
member whose name ends with `plate_1.gcode`, which also matches
`Metadata/not_plate_1.gcode`. When no member matches, it reads `names[0]`.
`--check` returns 0 for both of those, including a zip whose real
`Metadata/plate_1.gcode` has no `M620 S0A`, and a zip that has only
`Metadata/plate_2.gcode`. The existing test writes `plate_2` then `plate_1`
and does not cover a suffix collision. A normal Studio name,
`Metadata/plate_1.gcode`, is selected correctly.

File: `tools/bambu/send.py` lines 29–38.

```python
import zipfile
from pathlib import Path
import importlib.util
spec = importlib.util.spec_from_file_location("send", "tools/bambu/send.py")
send = importlib.util.module_from_spec(spec); spec.loader.exec_module(send)
path = Path("/tmp/lookalike.gcode.3mf")
with zipfile.ZipFile(path, "w") as z:
    z.writestr("Metadata/not_plate_1.gcode", "M620 S0A\n")
    z.writestr("Metadata/plate_1.gcode", "G90\n; no load\n")
# send.plate_gcode_text(path) == "M620 S0A\n"
# send.main([str(path), "--ams-tray", "0", "--check"]) == 0
# a zip of only Metadata/plate_2.gcode containing M620 S0A also returns 0
```

Smallest fix: read exactly `Metadata/plate_1.gcode` and return failure when
that member is absent.

### The print watcher exits 0 only after a held FINISH

Severity: medium. The held-FAILED fix still returns 1 (reproduced). When
`--max-hours` elapses first, `main` falls out of the loop and returns 0
whether the last state is `RUNNING` or `FAILED` with the hold still open.
A caller that treats 0 as a finished print will act on a job that is still
running, or on a failure that has not yet held.

File: `tools/bambu/monitor.py` lines 116–121 and the `return 0` at line 136.

The stub is the one in `tools/bambu/test_reporting.py`: fake credentials,
a fake paho client that delivers one report from `loop_start`, and a clock
that `sleep` advances. No network.

```text
--interval 0 --hold 2 --max-hours 0.02, state RUNNING -> 0
--interval 0 --hold 100000 --max-hours 0.001, state FAILED -> 0
--interval 0 --hold 2 --max-hours 0.02, state FAILED -> 1
```

Smallest fix: after the loop, return 0 only when the held state is `FINISH`. Otherwise return 1.

### The chamber light reports success only for a successful ledctrl result

Severity: medium. 🎯T29 returns 1 when a result is present and is not
`success`. The wait stops on the first `system` object whose command is
`ledctrl` or that contains any `result`. An acknowledgement with no
`result` leaves `result is None`, the failure test does not fire, and
`main` returns 0. A `get_version` report with `result: success` does the
same. A `ledctrl` result of `failed` still returns 1.

File: `tools/bambu/light.py` lines 46–55 and 72–75.

Same stub as the monitor. `light.main(["on", "--wait", "15"])` returns 0
for `{"system": {"command": "ledctrl"}}` and for
`{"system": {"command": "get_version", "result": "success"}}`.

Smallest fix: ignore a message unless `command == "ledctrl"` and `result`
is present. Return 0 only when that result is `success`.

### Rebuilding the fuzzy-grip project leaves an existing 3mf in place when it cannot finish

Severity: medium. The command exits non-zero, so this is not a silent
success. It still destroys the file it was asked to write. `ZipFile(path, "w")`
truncates `--out` before the modifier regex runs. A Studio project that
lacks `puzzle-tray-grip-modifier.stl` raises `SystemExit` after the
previous bytes are gone. The missing-AMS path returns before the zip is
opened; that one was not the failure.

File: `projects/puzzle-tray/fuzzy_3mf.py` lines 66–78.

```python
# Preset names must be flatten.DEFAULT_MACHINE / DEFAULT_PROCESS / DEFAULT_FILAMENT,
# and the machine start gcode must contain a real M620 S[ so the AMS check passes.
# Patch subprocess.run to write a 3mf with no modifier part, then run the script
# with --out pointing at 400 bytes of existing content.
# SystemExit: Modifier part not found in the assembled project
# the output is a 22-byte zip, not the original 400 bytes
```

Smallest fix: parse the modifier from the assembled project first, and
write `--out` only after the replacement text is ready (temp file, then
`replace`).

### An As-Cut publish replaces the previous generation completely or leaves it untouched

Severity: medium. The build is staged, and a refused export writes nothing.
The publish loop then `Path.replace`s one file at a time. An `OSError` on
the second replace leaves one destination on the new generation and the
other on the old one. `notes.txt` is not in the staging directory, so it
stays, which is what the reexport test wants. The process raises, so the
exit is not 0. A directory that already contains every expected name looks
complete. This is the replace loop, not the symlink behaviour left for the
owner.

File: `projects/ascut/ascut.py` lines 50–55.

```python
# Patch log load, both spec_from_log, export_mate, export_gauge, measure_mate
# and section_svg so export_all writes a.step, b.step and section.svg into its
# staging dir and never builds a solid. Pre-create out/a.step="old-a",
# out/b.step="old-b", out/notes.txt="keep". Raise OSError from Path.replace
# on the second call.
# Observed: OSError "disk full mid-publish"; b.step became "new-b";
# a.step stayed "old-a"; notes.txt stayed "keep".
```

Smallest fix: copy each destination aside before replacing it, and move the
copies back if a later replace raises.

### `tiles_fit` accepts a tile only when the whole tile lies in the pocket

Severity: medium. No shipped dissection failed an edge sample, so today's
tray exports are not known to be wrong. The gate `tray.py` calls before it
exports (`projects/dissections/tray.py` lines 66–77) returns true for a
convex tile whose vertices sit inside a concave outline while an edge
crosses the notch. The docstring says a reflex pocket is allowed and that
the tile lies inside. The test only checks the stored kerf (true) and kerf
12 (false).

File: `projects/dissections/cabinet.py` lines 606–626. Vertices are tested;
edges are not.

```python
import cabinet, geometry
outline = [(0, 0), (10, 0), (10, 3), (4, 3), (4, 6), (10, 6), (10, 10), (0, 10)]
tile = [(1, 1), (8, 1), (8, 9), (1, 9)]
dissection = {"arrangements": [{"outline": outline}, {"outline": outline}],
              "pieces": [{"id": "crosser", "start": tile, "end": tile}]}
# cabinet.tiles_fit(dissection, 0.35, 1.0) is True
# inset vertices (7.65, 1.35), (7.65, 8.65), (1.35, 8.65), (1.35, 1.35) are inside
# midpoint of the x=7.65 edge is (7.65, 5.0), and _point_in_polygon is False
# perigal, greek-cross and rectangle-square at their published kerf: fit True,
# and 20 samples along each kerfed edge stayed inside
```

Smallest fix: reject a tile when any point of an edge is outside the
outline. Sampling the midpoint catches this notch; a segment test is what
the claim in the docstring describes. `_covers` already walks edges for the
motion proof.

### The As-Cut section drawing shows the whole measured profile

Severity: low. The solid and the dimension labels are taken from the
measurement. The profile is a `polyline` of each edge start and does not
repeat the first point, so the closing edge is absent. A box's −Z face
comes back as the four corners in order, `(0,0) (0,2) (4,2) (4,0)`, and the
SVG still draws four points. The reader test compares labels, and the
fixture it uses has `section_xy: []`.

File: `projects/ascut/section_svg.py` lines 35–38. Points come from
`projects/ascut/measure.py` lines 113–126.

Smallest fix: repeat the first point at the end of the polyline, or emit a
`polygon`.

## Unconfirmed suspicions

- `scale-rails` `blend()` (`projects/scale-rails/scale_rails.py` lines 368–396) records a refused fillet in `unrounded` and the script still exits 0. The default build was not re-run. The robustness note on this same commit says `unrounded` is empty at the default.
- Triton tooth sections. The extra sample is the design tip: with the shipped modulus 1.5, 20 teeth and 45°, `deltas[-1] - delta_a` is 0 and the cylindrical radius is 16.061 mm, equal to `ra_outside`. The OpenSCAD range cited in the comment stops one step earlier (0.115 mm short of that radius). The 0.003 mm heel from the robustness note was not sectioned on a solid.
- Baby-gate hole placement (`2 + i * base_length / 7`) and the `span + margin` growth. No drawing. Not re-measured.
- Ring-hook `--plate` float32 vertices versus the STEP. Not re-measured.
- `geometry_record` occupancy. The two scale-rail STLs in `noise.mesh_hash_mismatches` are checked on a 1 mm grid. A move inside a cell that keeps the bounding box was not built. The allowances are the 🎯T29 decision and are not re-raised. The checker also does not call `is_valid`; that is cited under the router defect rather than as a second finding.
- `ftp.py` line 58 sends `STOR ` plus the raw `--name`. On this Python 3.13, `ftplib` raises `ValueError: an illegal newline character should not be contained` before the STOR is written, so a CRLF in the name does not become a second command. A `../` name was not given a completed transfer. The printer was not contacted.
- Monitor disconnect. `on_disconnect` does not clear `got`. A stale `RUNNING` that then hits `--max-hours` is the timeout defect above; a live drop was not simulated on its own.
- Numbered gcode such as `N100 M620 S0A` fails `has_ams_load` (the first token is `N100`). That refuses a file that does contain the load. It was not executed, and it fails closed.

## Coverage

Read in full: `projects/export_part`, the As-Cut package (`ascut.py`, `measure.py`, `dovetail.py`, `log.py`, `gauge.py`, `section_svg.py`), `puzzle_tray.py`, `fuzzy_3mf.py` and its test, `mixer_stand.py`, `express_1m2_stand.py`, `scale_rails.py` and `test_scale_rails.py`, `router_bit_rack.py`, `ring_hook.py`, `triton_lifter.py`, `screw_box_partitions.py`, `baby_gate_latch.py`, `bosch_adapter.py`, `rotary_bearing.py`, `led_stumps.py`, `starlock_holders.py`, `machinist_square_mount.py`, `nailgun_tip.py`, `magnet_tube.py`, `projects/dissections/tray.py`, `tools/geometry_record.py`, and the Bambu tools `send.py`, `ftp.py`, `flatten.py`, `monitor.py`, `status.py`, `light.py`, `snap.py` with `test_send.py`, `test_reporting.py`, `test_flatten.py` (98 lines) and `test_fuzzy_3mf.py`.

Read in part: `projects/dissections/cabinet.py` (construction through the overlap tests, and `tiles_fit` through `write_json`; the motion-application middle was not a straight read), `test_cabinet.py` lines 200–289, `projects/haberdasher/geometry.py` from the area helpers through `tiles_fit` (the hinged proof below that was not re-read), `oracle_expect.py` lines 1–120 of 230, `test_ascut_oracle.py` lines 220–379 of 380, `catflap_rpi.py` through the camera and port cuts, and the `noise` object in `docs/geometry-baseline.json`.

Not read: `tools/test_geometry_record.py`, the rest of the baseline JSON, `creds.py`, and the installed Bambu preset tree. `Polygon`'s default align was checked in build123d 0.13.0 (`(Align.NONE, Align.NONE)`); a four-point polygon kept its bounding box, so sketch recentering was not pursued. The 17 default part builds were not all re-meshed. The router solid and a one-hole catflap frame were.
