# Geometry robustness of threedee (2026-11-22)

Status: **first pass**, written early so that a cut-off run still leaves a
usable report. Sections are filled in and committed one at a time.

Question: is the geometry robust? Each part script must give manifold,
watertight, positively oriented output with no self-intersection, with walls
and features large enough to print, for every parameter value it accepts.

Base: `master` `09a057d`. Tools: build123d 0.13.0 (OCCT via OCP), numpy,
scipy, all from the locked `.venv`; nothing added.

Tooling, all under `docs/analysis/geometry-robustness-2026-11-22/`:

- `meshcheck.py`: an independent validator. BREP layer: solid count,
  `BRepCheck_Analyzer`, closed shells, `BRepAlgoAPI_Check` (self-interference
  and small edges) per solid, pairwise overlap of the solids in a compound.
  Mesh layer, on the binary STL that build123d writes at the script's own
  tolerance: vertices welded on exact float32 coordinates; every undirected
  edge used exactly twice and once in each direction; degenerate triangles;
  signed volume against the BREP volume; connected components; and
  normal-ray wall thickness and air gap at area-weighted random surface
  points (a nearest hit that grazes, within 60 degrees of parallel, is the
  neighbouring face of an edge, not a wall, and the sample is dropped).
- `calibrate.py`: validator checks on shapes with known answers: a 0.6 mm
  plate reads 0.600, a 0.5 mm tube reads 0.4998, a fused coincident-face
  pair is one valid solid, two boxes touching on an edge give one
  non-manifold edge and two misoriented edges, an overlapping two-box
  compound is reported as an overlap of 500 mm³.
- `sweep.py`: runs a part script whole, with chosen top-level numeric
  assignments replaced, and a stand-in `export_part` that captures the shape
  the script would write. The script's own `ValueError` guards define the
  accepted range; only accepted parameter sets are judged.

## First results (defaults)

| Part | Solids | Validator problems | Least wall (ray) | Note |
|---|---|---|---|---|
| magnet-tube | 1 | none | 0.50 mm | owner decision (wall is `outer_d = inner_d + wall`, faithful to the deleted SCAD); not judged |
| nailgun-tip | 1 | none | 0.75 mm | |
| led-stumps | 14 | none | 2.75 mm | |
| baby-gate-latch | 2 | none | 0.33 mm | at the arrowhead barb, a 58 degree point by design |

The remaining parts, the sweeps and the near-degenerate cases follow.
