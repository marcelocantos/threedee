# Independent review of the geometry fixes, 2026-11-24

Reviewed Grok's branch `filler/fix-analysis-2026-11-22`, commits
`c75109b`, `1ff9e08`, `06ed2e7`, and `4c990e5`, against local master
`09a057de8dd2adfd5598414e8065e598543d71e3`. The merge base is that master
commit. The worktree was clean at the start. No uncommitted maker work or
tool output needed disposition.

The source is the geometry-robustness report dated 2026-11-22 in the sibling
`filler-analysis-2026-11-dbbbb4cfb703cb35` worktree. Its D1 section explicitly
reserves the choice of side of the ring tangency for the owner. Reviewed the
project instructions, the Python rules, all four diffs and their tests, the
new shape helper, the baseline changes, and the real export path.

## Verdicts

| Target | Verdict | Deciding evidence |
| --- | --- | --- |
| 🎯T30 | Not achieved: geometry checks confirmed; functional change needs the owner | Undo: `5 failed`, including `5 self-intersection fault(s)` on defaults and `d=0.0008`, and `2 non-manifold edges` on the other three cases. Restored tests pass in the full suite. The latch contact moves axially by 0.05 mm; there is no mating part or physical snap test. |
| 🎯T31 | Not achieved: mesh repair confirmed; functional change needs the owner | Undo: `AssertionError: 4 open edges`. Restored CLI STL: `open: 0, nonmanifold: 0`. The opening radius changes from 106.54053377838 to 106.49053377838 mm, a 0.1 mm decrease in diameter. Seating remains unverified. |
| 🎯T32 | Repaired verification; achieved | Undo: both refusal cases fail with `DID NOT RAISE ValueError`. Restored strict exception tests pass in the full suite. Default CLI export has 14 solids, zero open/non-manifold edges, and identical STEP metrics and STL hashes to the base. |
| 🎯T33 | Confirmed; achieved | Undo: default and padding 4 fail `assert shape.is_valid`; the untilted control still passes (`2 failed, 1 passed`). Restored variants pass. All 100 real exported bit bores have identical radii, axis locations/directions, bounds and areas (`max delta 0.0`). |

The targets are updated through the local `bullseye` CLI. 🎯T30 and 🎯T31
remain identified; their acceptance now records the owner's functional-fit
requirement from this review request. Their maker changes are retained for
owner review; no alternative fit or repair was chosen.

## Experiments and functional comparison

Pueue task 1523, `threedee review undo tests`, restored each production
script from `git show 09a057d:projects/<part>.py` while keeping the tests.
For each script it ran:

```text
uv run --frozen --offline --with pytest python -m pytest -q -p no:cacheprovider -p no:asyncio projects/test_<part>.py
```

Each run exited 1 for the reasons above. Every source was saved as bytes,
restored in `finally`, and compared byte-for-byte after restoration. A final
`git diff --exit-code 4c990e5 --` on the four production scripts exited 0.

Pueue task 1524, `threedee review functional exports`, ran each real script
at the base and tip through `tools/geometry_record.py:run_part`, using the
locked offline environment and the real exporter. This comparison did not
replace `export_part` with a fake. The generated numerical evidence is in
[geometry-fix-review-2026-11-24.json](geometry-fix-review-2026-11-24.json).

- Bosch: outer bounds stay identical, but the tab centre after the final
  inversion moves from z=11.54 to z=11.49 mm. The tab remains part of one
  solid. That establishes attachment, not deflection, retention or a working
  snap fit. Unchanged overall bounds do not establish unchanged function.
- Bearing: the changed cylindrical opening occupies z=1.4..2.8 mm. The
  bearing pin/collar dimensions, recess and outer bounds are unchanged.
  Those facts do not establish that the smaller opening clears the mating
  ring. The 0.05 mm constant has no mating-part tolerance evidence.
- LED stumps: all measured default STEP properties and both STL hashes are
  identical. No default functional dimension changes.
- Rack: all 100 holes retain radius 3.3125 mm and their full cylindrical
  wall signatures. The outside bounds are identical. STEP volume differs
  by 0.000004895584424957633 mm³, with no change to the measured bit seats.
  The clipping operations both keep z >= 0 for the tested design. These
  checks support holding the same bits without a physical print test.

The base rack's **in-memory** BREP is invalid. STEP export/import heals its
topology, so both imported STEP solids are valid. The undo tests evaluate
the raw built shape; the functional comparison uses the actual STEP and
STL artifacts. They decide different properties.

## Repairs added by this review

1. The new Python files accidentally matched the Makefile's `projects/*.py`
   generator glob. The default Make plan included the four test modules
   and `shape_exec.py`, including pytest imports unavailable in the CAD-only
   environment (`find_spec('pytest')` returned `None`). Added a regression comparing the actual forced
   Make plan with the recorder's existing part registry. Before the repair
   it failed with all five unexpected script names; after filtering those
   names from `PROJECTS`, it printed `1 passed, 3 deselected`. 🎯T34 records
   this finding and repair.
2. The LED refusal tests accepted a successful export if it was manifold or
   non-overlapping. They did not require refusal. As a counterexample, both
   original refusal tests passed when their loader returned the default
   spacing-12 shape for spacing 10 and 9. They now require
   `pytest.raises(ValueError, match="spacing")`. Undoing the real guard
   fails both strengthened tests, and restoring it passes both.

No existing assertion was weakened, no test was skipped, no geometry was
special-cased, and no baseline tolerance was expanded. The maker's updated
baseline metrics for the four inspected parts agree with the fresh exports.

## Full gate

Pueue task 1525, label `threedee review gate`, runs exactly once:

```text
env OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 sh -c "uv run --frozen --offline --with pytest python -m pytest -q -p no:cacheprovider -p no:asyncio && make && make geometry-check"
```

Task 1525 completed successfully, exit 0:

```text
92 passed, 2083 subtests passed in 78.19s (0:01:18)
Ran 4 tests in 0.035s
OK
geometric identity holds for 17 parts with STEP tolerances on 3 artifact(s)
```

`make` succeeded between pytest and the geometry check. A separate artifact
check against the committed baseline's filenames found `17 registered
parts, 42 non-empty STL/STEP files` and `No helper or test build stamps`.
🎯T34 is achieved with that evidence. The full pytest suite was run once.

## Skips and limits

- 🎯T28, the magnet-tube wall and the nailgun tip are untouched as requested.
- 🎯T1.10 requires GitHub license-detection evidence, which is outside this
  no-network review. No licensing change was made.
- No physical snap, insertion force, bearing-ring seating or print test was
  performed. Those are material limits for 🎯T30 and 🎯T31.
- The mesh edge counters discard triangles with repeated vertices. Real
  default Bosch and bearing STLs retain respectively two and four such
  collapsed triangles, also present at the base. Passing the requested edge
  checks is not a claim that every triangle is nondegenerate.
- Only the parameter cases named by these targets were checked. This does
  not certify every unguarded Bosch parameter combination in the source
  report, nor a repository-wide robustness repair.
- Journey exception: these CAD-only targets are checked through the real
  OCCT kernel and CLI export artifacts, with no agent/provider backend.
  Physical fit is explicitly left unverified rather than inferred from a
  hermetic geometry test.

No network, device, credential, service, installation, push, pull request,
release, tag or Pueue-settings operation was used. All verification ran
serially with at most two numerical-library workers and shared build caches.
