# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A parametric generator for a single laser/CNC-cut acrylic wall-mount plate that holds a
"transistor clock" PCB in a picture-frame reveal. `design.py` is the only source file; it
emits three artifacts into `output/` (committed, so layout changes show up in diffs)
consumed by a CNC cutting service and by humans checking the layout. Reference material
(the manual PDF, `nicks_clock.jpeg`) lives in `docs/`.

## Commands

`mise` provisions the toolchain (`python`, `uv`, `ruff`, `ty`) — run `mise install` once.
`uv`/`ruff`/`ty` versions are pinned in `mise.toml`.

- `mise run build` — run `design.py`, regenerating `output/transistor_clock_mount_CUT.svg`,
  `output/..._PREVIEW.svg`, and `output/transistor_clock_mount.dxf`. Equivalent to
  `uv run design.py` (which creates `output/` if missing).
- `mise run lint` — `ruff format --check` + `ruff check` on `design.py`.
- `mise run fmt` — `ruff format` + `ruff check --fix` on `design.py`.
- `mise run typecheck` — `ty check design.py`. Kept separate from `lint` because `ty` is
  pre-1.0 preview software; an upgrade quirk shouldn't block `build`.
- `mise run preview` — rasterize `output/..._PREVIEW.svg` to `output/..._PREVIEW.png` via
  Inkscape (`brew bundle` installs the Inkscape cask from the `Brewfile`).

`design.py` uses only the standard library (`math`, `pathlib`, `typing`); `uv run` needs no
lockfile or `pip install`. Ruff config lives in `ruff.toml` (100-col lines; the DXF header
list in `DxfWriter.text()` is fenced with `# fmt: off` to keep group-code/value pairs on one
line). There are no tests — verification is visual (via `output/..._PREVIEW.svg`/`.png`) plus
`ty` for types.

## Architecture

Geometry is defined **once** in `build_shapes()` as a flat list of primitive dicts, each a
`TypedDict` (`RRect`, `Rect`, `Circle`, `Keyhole`) tagged by a `Literal` `"type"`
field and unioned as `Shape`. `shape_to_svg()` and `shape_to_dxf()` dispatch on that tag with
`if s["type"] == ...` chains (which `ty` narrows — `in (...)` tuples do NOT narrow, so keep
the `==` form). Adding a feature means editing `build_shapes()` and, for a new primitive,
adding a `TypedDict` + a `Shape` union member + a branch in both render functions.
`keyhole_geometry()` is shared math used by both renderers.

Three outputs, same shape list:
- `_CUT.svg` — cut lines only (black stroke, no fill), for the cutter.
- `_PREVIEW.svg` — same shapes plus non-cut reference overlays (dashed board outline, LED
  digit band, point labels) so a human can sanity-check placement. Overlays are drawn in
  `write_preview_svg()` and are NOT part of the geometry.
- `.dxf` — hand-written DXF R12 (`LINE`/`CIRCLE`/`ARC` entities, `$INSUNITS = 1` inches) via
  the small `DxfWriter` class. No CAD library.

### Coordinate systems (easy to get wrong)

- All units are **inches** throughout.
- **Board-relative** coords (origin = PCB top-left) vs **plate-relative** coords
  (origin = plate top-left). `b2p()` converts by adding the margins.
- SVG is **y-down**; DXF/CAD is **y-up**. `shape_to_dxf()` builds points in SVG y-down space
  and calls `flip_y()` at emit time. DXF arc angles are CCW in the flipped (y-up) frame — the
  angle bookkeeping in the `keyhole`/`rrect` DXF branches depends on this.

## Measured vs. placeholder dimensions

The board outline (`BOARD_W`/`BOARD_H` = 254 mm x 287 mm) and the four `MOUNT_HOLES` centers
are measured from the physical board (2026-08-29) and are no longer placeholders. The four
holes are asymmetric, so each center is listed explicitly in the `MOUNT_HOLES` dict in
board-relative inches; the `mm()` helper converts the tape-measure numbers. PCB holes are
4 mm and the kit standoff screws are M4; the plate cuts plain M4-clearance circles
(`MOUNT_HOLE_D`) at those centers — an earlier vertical-slot design was dropped after a real
hardhoard cut showed the slot's long axis made hand-assembly alignment harder, not easier.

Still a `PLACEHOLDER`: the cable pass-through (`CABLE_HOLE_BOARD_X`, and `CABLE_HOLE_BOARD_Y`
which is derived from the bottom-left mount). When given a real measurement, update these and
rerun `mise run build`. `docs/transistor_clock_manual.pdf` and `docs/nicks_clock.jpeg` are
the reference material.

Design intent worth preserving: the reveal margin is uniform on all four sides. Keyholes sit
INSIDE the board frame, in the same x-columns as the top mount holes but with one symmetric
edge inset (`KEYHOLE_EDGE_INSET`, not the mount holes' measured L/R asymmetry), dropped just
below the top holes. They are oriented entry-circle-DOWN (`y2 < y1` in the `Keyhole` dict) so
the plate drops onto the wall screws under gravity and the shanks ride up into the narrow
resting slots; `keyhole_geometry()` and both render branches handle either orientation.
