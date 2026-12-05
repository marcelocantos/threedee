# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Refusals for the long clip, before any mesh is written.

No manifold import. The periodicity ceiling is a reviewed literal, not the
symmetric difference a run just printed.
"""

from __future__ import annotations

# mm³. A jaw whose adjacent periods differ by more than this does not export.
PERIODICITY_CEILING_MM3 = 1.0


def require_periodicity(err, ceiling=PERIODICITY_CEILING_MM3):
    if err > ceiling:
        raise SystemExit(f"periodicity error {err}")


def require_one_component(nb, na):
    if nb != 1 or na != 1:
        raise SystemExit(f"splice left extra components B={nb} A={na}")


def commit_mesh(path, name, V, F, grid, closed, write):
    """Write the mesh only when the weld stayed closed. An open grid does not."""
    if grid == -1 or grid == -1.0 or not closed:
        raise SystemExit(f"{name} is not closed after export (grid {grid})")
    write(path, V, F)
