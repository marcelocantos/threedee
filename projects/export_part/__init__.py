# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Shared STL, STEP and viewer calls.

Part scripts keep their own geometry. Keyword arguments are passed
through, so a caller that omits tolerance gets build123d's defaults.
"""

from __future__ import annotations

import build123d


def require_span(size_z, size_x, thickness, length, thickness_tol=1e-6, length_window=1.0, what="solid"):
    """Refuse a solid whose thickness or plan length is not the designed span.

    SystemExit, not assert, so python -O cannot skip it. Callers run this
    before they write a mesh.
    """
    if abs(float(size_z) - float(thickness)) > thickness_tol:
        raise SystemExit(f"{what} thickness {size_z} != {thickness}")
    if abs(float(size_x) - float(length)) > length_window:
        raise SystemExit(f"{what} length {size_x} is not near {length}")


def export_stl(shape, path, **kwargs):
    return build123d.export_stl(shape, path, **kwargs)


def export_step(shape, path, **kwargs):
    return build123d.export_step(shape, path, **kwargs)


def preview(*shapes):
    try:
        from ocp_vscode import show

        show(*shapes)
    except ImportError:
        return
