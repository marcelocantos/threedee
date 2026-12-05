# Libraries and environments

A map of the helpers in this repo, what they actually do, and which
Python environment to use. Things that look like libraries but are not
in the tree are called out at the end.

## Python environments

There are two interpreters you will meet on Colossus, and they are not
interchangeable.

**Worktree `.venv`**, selected by `uv run --frozen --offline` and by
`make`. This is the CAD environment: `build123d` 0.13.0, `numpy`,
`manifold3d`, OCP. It does not install `paho-mqtt` or `trimesh`. Use it
for every Makefile part and for `projects/crocodile-clip/crocodile_clip_long.py`
(the long-clip generator uses `manifold3d`, `numpy`, and `thumb_release.py`,
not `trimesh`).

**`~/.py/bin/python`** (CPython 3.13, a separate prefix). Interactive
`python` on this machine often resolves here. It has `paho-mqtt`,
`trimesh`, `build123d`, and `manifold3d`. Use it for the Bambu MQTT
tools (`send.py`, `status.py`, `monitor.py`, `light.py`), or install
`tools/bambu/requirements.txt` into the environment you really run them
from.

If `VIRTUAL_ENV` points at `~/.py`, `uv run` prints a warning and still
uses `.venv`, unless you pass `--active`. Do not "fix" that warning by
adding `paho-mqtt` to `pyproject.toml` or by running CAD under `--active`
without a reason. The split is real; leave the locked CAD environment
alone until someone decides to change it on purpose.

`flatten.py` and `tools/geometry_record.py` can run under `uv run`. The
`ascut-oracle` Make target currently invokes bare `python`, which may be
`~/.py` rather than `.venv` depending on the shell.

## `projects/export_part`

Thin wrappers used by the Makefile parts:

- `export_stl(shape, path, **kwargs)`
- `export_step(shape, path, **kwargs)`
- `preview(*shapes)` — calls `ocp_vscode.show` if that package is
  present, otherwise returns silently.

Keyword arguments pass through to build123d, so omitting a tolerance
keeps build123d's defaults. Part scripts keep their own geometry; this
package does not.

## `tools/geometry_record.py`

The default build includes the crocodile thumb release and the dress-dummy foot. This script records geometric identity of the original 17 `PARTS`: volume,
bounding box, centre of mass, and face count from the STEP solid, plus
a mesh hash of the STL the script actually wrote (SHA-256 of triangle
records sorted by their bytes, so triangle order and the STL header do
not matter). `--out` records two runs and proposes STEP tolerances
from their difference. `make geometry-check` trusts the edited
`docs/geometry-baseline.json` and does not remeasure noise. Unstable
STL area is stored and not compared. The scale-rail triangle spans are
leftover margins.

```sh
uv run --frozen --offline python tools/geometry_record.py --out docs/geometry-baseline.json
uv run --frozen --offline python tools/geometry_record.py --check docs/geometry-baseline.json
```

`make geometry-check` drives this. It rebuilds those original 17 `PARTS` and does not include the thumb release or the foot.

## `tools/bambu/`

LAN printer tools. See [bambu-tools.md](bambu-tools.md). They are a
small library plus CLIs (`creds`, flatten, FTPS, MQTT send / status /
monitor, camera, light), not a CAD dependency.

## Crocodile clip

`projects/crocodile-clip/thumb_release.py` generates the v3.8
thumb-release tooth, hole, front-ramp cutter, and snap-off leaf, and
assembles them onto the official jaws. The official jaw mesh stays
byte-identical; features are normal or negative parts. Do not edit this
file as part of long-clip work.

`projects/crocodile-clip/crocodile_clip_long.py` imports v3.8 unchanged
and stretches the jaws by splicing `N` extra tooth periods at a measured
pitch. Splice implementation:

- Official jaws are prisms along a slight angle from `V_B`; teeth repeat
  every `TOOTH_PITCH = 6.7560 mm` along that axis.
- Each jaw is cut at `s = 68.0 mm` and `s + pitch`, the slab is
  replicated, and the distal piece is shifted by `N * pitch`.
- Union uses `manifold3d.Mesh64` with `SEAM_OVERLAP = 0.30 mm`, then
  `set_tolerance(0.01)` plus `simplify`, keeping the largest component.
- Hinge-centred features (tooth, hole, ramp, B leaf, and the long-clip
  A-tip leaf) are regenerated at the new radius, not merely translated.
  A snapshot of the v3.8 constants makes `derive()` idempotent after
  those overrides.

Flags (from `--help`): `--n` (default 29), `--target-length` (closed
length in mm, rounded to a whole period), `--open-angle`, `--out`,
`--no-step`, `--fit-open-angle` (largest `N` that fits the bed at that
opening).

Run from the repo root:

```sh
uv run --frozen --offline python projects/crocodile-clip/crocodile_clip_long.py
```

Project narrative, version history, and print status:
[projects/crocodile-clip/README.md](../projects/crocodile-clip/README.md).

Swing, latch, skin, and preview checks for the long variant were run
from ad-hoc scripts (developed under `/workspace/crocodile-clip/long/`
on the shared box, with copies sometimes left in the gitignored
`projects/crocodile-clip/export/long-analysis/`). They are not a tracked
library yet. The *requirement* is tracked: any moving part gets a swing
and latch check before slicing, and the results are shown in Orthograph
and in stills.

## What is not in this repo

- There is no kinematics package under `tools/` or `projects/`.
- There are no Orthograph push scripts. Placements use the
  `user-orthograph-tailnet` MCP tools directly. See
  [orthograph.md](orthograph.md).
- Official third-party 3MFs that a project README marks as
  personal-print only must not be committed.

## Makefile notes

`make` builds the listed generators into each project's `export/` (often
via a stamp file). The crocodile-clip stamp is on `make all`. It builds
`thumb_release.py` only, not `crocodile_clip_long.py`. `make clean`
removes `projects/crocodile-clip/export` and
`projects/dress-dummy-foot/export`.
