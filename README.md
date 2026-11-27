# threedee

Parametric 3D-printable parts, built with [build123d](https://github.com/gumyr/build123d).

The CAD kernel is the pinned `build123d` release in `pyproject.toml`. `uv.lock` pins the rest. `make` runs that interpreter from the worktree `.venv`.

```bash
uv sync     # create .venv and install the lockfile
make        # build the default part set to its export/ directories
make clean  # remove the default build outputs
```

STL and STEP files are gitignored. The default build covers the twelve top-level designs and the trolley key, scale rails, puzzle tray, SSD stand, and mixer stand. The other generators have their own entry points under `projects/ascut/`, `projects/haberdasher/`, `projects/dissections/`, `projects/crocodile-clip/`, and `projects/(removed)`.

Run `make geometry-check` to rebuild the default part set and compare its STEP and STL exports with the pre-refactor baseline. The [independent comparison](docs/geometry-after.json) also covers the separate generators.

Convergence targets live in `bullseye.yaml`. Agent instructions live in [AGENTS.md](AGENTS.md): the print process, the X1 Carbon, Orthograph design review, libraries, and approval gates. The longer guides are [docs/orthograph.md](docs/orthograph.md), [docs/printing.md](docs/printing.md), [docs/bambu-tools.md](docs/bambu-tools.md), and [docs/libraries.md](docs/libraries.md).
