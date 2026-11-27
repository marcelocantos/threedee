# Independent fix review, 2026-11-27

Reviewed `filler/fix-hunt-2026-11-26` at `27bef4487c1d89848a49a940fced3d95a73d96b8`
against merge base `09a057de8dd2adfd5598414e8065e598543d71e3` (`master`).
The initial worktree was clean. No maker commit was amended or removed.
All eleven targets were still identified when review began; none had a
premature achievement to revert.

## Verdicts and deciding evidence

Verification used Python 3.13.0 and build123d 0.13.0 through the frozen,
offline uv project environment. The full suite ran **once**, from a script
file in Pueue group `default`, task **2019**:

```text
uv run --frozen --offline --with pytest python -m pytest -q -p no:cacheprovider -p no:asyncio
100 passed, 2083 subtests passed in 138.20s (0:02:18)
```

The suite result describes the maker tip. The subsequent repairs were
verified with the focused commands below; a second full suite was not run.

For the table, `pytest` means
`uv run --frozen --offline --with pytest python -m pytest -q -p no:cacheprovider -p no:asyncio`.
Each listed selection passed in the full suite. Pueue **2030** temporarily
undid each production fix, retained its tests, and ran these selections:

| Target | Verdict | Command after `pytest` | Deciding undo output |
| --- | --- | --- | --- |
| 🎯T35 | Confirmed | `projects/test_catflap_rpi.py -k camera_bore_and_recess` | `assert -11.0 == -7.5`; 1 failed |
| 🎯T36 | Confirmed | `projects/test_triton_lifter.py -k hex_socket` | `assert 9.826794919243113 == 10.2`; 1 failed |
| 🎯T37 | Confirmed | `tools/bambu/test_flatten.py -k uncommented_load_command` | Comment, embedded substring and missing template: `assert 0 == 1`; 3 failed, 1 passed |
| 🎯T38 | Confirmed | `tools/bambu/test_send.py -k 'lookalike_plate_name or plate_one_is_absent'` | Both wrong-member cases: `assert 0 == 1`; 2 failed |
| 🎯T39 | Repaired | `tools/bambu/test_reporting.py -k timeout_is_not` | All three timeouts: `assert 0 == 1`; 3 failed |
| 🎯T40 | Confirmed | `tools/bambu/test_reporting.py -k not_a_ledctrl_result` | All three unrelated/incomplete replies: `assert 0 == 1`; 3 failed |
| 🎯T41 | Repaired | `projects/puzzle-tray/test_fuzzy_3mf.py -k failed_rebuild` | Existing bytes replaced with an empty ZIP; 1 failed |
| 🎯T42 | Confirmed | `projects/dissections/test_cabinet.py -k edge_that_leaves` | `AssertionError: True is not false`; 1 failed |
| 🎯T43 | Confirmed | `projects/ascut/test_ascut_oracle.py -k later_replace_fails` | Newly published `section.svg` remained after failure; 1 failed |
| 🎯T44 | Confirmed | `projects/ascut/test_ascut_oracle.py -k closes_the_measured` | `assert 4 == 5`; 1 failed |
| 🎯T45 | Confirmed; oracle strengthened | `projects/test_router_bit_rack.py -k valid_solid` | `assert False` at `solid.is_valid`; 1 failed |

The run ended with
`ALL ELEVEN UNDO CHECKS FAILED AS EXPECTED; SOURCES RESTORED`.
For 🎯T35/🎯T36/🎯T45 the undo retained the importable helpers and reverted only
the cutter alignment, hex radius, or final clip operation. Thus the tests
failed on geometry, rather than missing helper names. Other production
files were restored verbatim from the merge base. Every experiment restored
the saved source bytes in `finally` and checked their equality.

### Repairs and additional coverage

🎯T39 still counted time spent in FAILED toward a later FINISH, and missed
state changes between periodic log lines. Three timed fake-report tests
failed before repair: two returned 0 instead of 1; the positive case
returned at 3 seconds rather than waiting until 5. The repair times each
received state transition and checks holds independently of logging.

🎯T41's temporary ZIP changed a successfully replaced file's permission
bits from 0640 to 0600. The new existing-output case failed with
`assert 384 == 416`. The repair copies the previous mode to the staged ZIP
before replacing the destination.

```text
pytest tools/bambu/test_reporting.py projects/puzzle-tray/test_fuzzy_3mf.py
24 passed in 0.04s
```

The rack test now freezes the pre-repair volume required by 🎯T45, rather
than reading a current baseline that the same change can rewrite. It also
requires exactly one solid. As-Cut rollback injection now fails each of the
four staged filenames in turn, covering rollback after both new files and
replaced files, independently of directory iteration order. The SVG test
explicitly asserts that an empty measured wire emits no polyline.
Repeating the As-Cut undo against this expanded fault matrix produced
`3 failed, 1 passed, 26 deselected in 1.60s`: the first failing replacement
leaves the old directory intact, while each later failure exposes a partial
publish in the base implementation. The source was restored byte-for-byte.

```text
pytest projects/test_router_bit_rack.py projects/ascut/test_ascut_oracle.py -k 'valid_solid or later_replace_fails or svg_dimensions or closes_the_measured'
7 passed, 24 deselected in 5.66s
```

After that undo and a POSIX-only marker on the permission assertion's
Windows-inapplicable case, the focused As-Cut rollback and fuzzy project
cases gave `7 passed, 27 deselected in 1.57s`; nothing was skipped on macOS.

## Geometry baseline audit

Pueue **2028** ran the base and head versions of each of the three scripts
through their real STL and STEP exporters into separate scratch directories.
Only the optional viewer was suppressed. Fresh exports matched both sets
of recorded face counts and sorted-triangle mesh hashes. STEP comparisons
allowed at most 1e-6 mm³ in volume and 1e-7 mm in bounds/centre coordinates
for round-trip arithmetic; no baseline or production tolerance was changed.
An initial comparison (task **2025**) stopped on a 3.6e-11 mm³ catflap volume
difference because that review script initially required string equality.

| Part | Base STEP volume, mm³ | Corrected STEP volume, mm³ | Faces | Bounding box |
| --- | ---: | ---: | --- | --- |
| Catflap | 53965.973707541722 | 54062.318596032841 | 93 to 95 | Unchanged |
| Lifter pair | 6313.9655367207661 | 6247.4072303476378 | 2977 to 2977 | Unchanged |
| Router rack | 107751.89554136177 | 107751.89554625735 | 1701 to 1966 | Unchanged |

For the catflap, independently applying only the specified base-aligned
cone and corner-aligned square to the base housing reproduces the corrected
volume and 95 faces. The screws and all other cuts are retained. The
96.3448884911 mm³ volume increase is due to those cutter changes alone.

For the lifter, subtracting the independently calculated 10.2 mm across-flats
hex from the base gear/mount blank reproduces the new hex solid. The second,
round-socket solid remains unchanged. The outer bounds and face count stay
fixed; only the larger hex pocket removes more material.

For the rack, the source retains every parameter, mount and hole and the
15° tilt. Applying the XY split to the base's valid pre-clip body reproduces
the new rack. Both Boolean differences, old-minus-new and new-minus-old,
have zero volume and zero solids. Because the old BREP is invalid, those
differences alone are insufficient: sections at z=0.01, 0.5, 1.5, 3, 7, 10
and 13 mm were also compared and have equal areas to 1e-4 mm². The new rack
is one valid solid, and its minimum z is within 1e-4 mm of zero.

The 265 additional rack faces are exactly additional planar bottom faces:
one z=0 face becomes 266. The cylinder count stays 206 and the cone count
stays five. The bottom area changes only from 19513.32241790288 to
19513.322417954707 mm², and total STEP area changes by the same 5.2e-8 mm².
Thus the face-count increase comes from partitioning the bottom, without
changing the rack's occupied geometry. The exported volume delta is only
0.00000489558 mm³. The review run ended `GEOMETRY REVIEW PASS`.

The standing geometric regression gate also ran once, from a script file
in Pueue group `default`, task **2034**, and exited 0:

```text
make geometry-check
Ran 3 tests in 0.024s
OK
geometric identity holds for 17 parts with STEP tolerances on 3 artifact(s)
```

This rebuilt the three corrected parts and all fourteen other default
parts. The baseline and its tolerances were unchanged by review.

## Commit inventory

Commits reviewed after the merge base, in order:

```text
d01c8e2 Record the 2026-11-26 defect hunt.
ee530fc Rename the 2026-11-26 defect hunt report to its date.
6fe1ddb Seat the catflap camera bore and recess on the screw frame (🎯T35)
f891e59 Size the lifter hex pocket across the flats (🎯T36)
21d6c7a Accept a flattened profile only for an uncommented AMS load (🎯T37)
e0448ae Check exactly the plate the printer is told to run (🎯T38)
bd2a27f Exit 0 from the print watcher only after a held FINISH (🎯T39)
9d6b1bb Report chamber-light success only for a ledctrl result (🎯T40)
8f16040 Leave the previous fuzzy-grip project in place when a rebuild cannot finish (🎯T41)
a036808 Require every tile edge to lie inside the pocket (🎯T42)
c473e31 Roll an As-Cut publish back when a later replace fails (🎯T43)
5c3f42d Close the As-Cut section polyline on the measured profile (🎯T44)
ed538a3 Split the router-bit rack on z=0 instead of cutting a coincident box (🎯T45)
27bef44 Record the corrected catflap, lifter, and router solids
```

Review added `7ed7be5 Reset watcher holds on state changes and preserve 3MF modes`,
plus the commit containing this report, the strengthened CAD/As-Cut checks
and the remaining target attestations. All eleven targets are now achieved
with independent run evidence. The three geometry baseline records were
accepted without further modification.

## Skipped work and limits

The remaining frontier is 🎯T1.10 and 🎯T28. 🎯T1.10 requires GitHub license
detection, a remote-service check excluded by the brief. 🎯T28 is explicitly
an owner decision, as are 🎯T30 and 🎯T31; all three were left unchanged.

No printer, chamber light, device, Keychain, installed Bambu presets or
real credentials were accessed. No job was sent. Reporting tests replace
MQTT, credentials and clocks before loading commands; sender subprocesses
use only `--check`. Fuzzy project tests run the real ZIP rewrite with
synthetic presets and a stubbed slicer. As-Cut rollback tests use the real
filesystem with a replace fault and stub only CAD generation; the full
suite separately exercises the real As-Cut CLI and CAD kernel.

These hermetic checks are explicit exceptions to a live hardware journey:
they decide parsing, exit status and file publication, while the owner's
instructions prohibit the hardware path. Actual printer protocol behavior,
Bambu Studio integration and physical fit were not verified. No push, PR,
tag, release, deployment, installation or service restart occurred.
Temporary review scripts, exports and only this review's Pueue tasks are
removed after recording results here.
