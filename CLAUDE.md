# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A parametric generator for a single laser/CNC-cut acrylic wall-mount plate that holds a
"transistor clock" PCB in a picture-frame reveal. `design.py` is the only source file; it
emits three artifacts consumed by a CNC cutting service and by humans checking the layout.

## Commands

- `mise run build` — run `design.py`, regenerating `transistor_clock_mount_CUT.svg`,
  `_PREVIEW.svg`, and `transistor_clock_mount.dxf`. Equivalent to `python3 design.py`.
- `mise run preview` — rasterize `_PREVIEW.svg` to `_PREVIEW.png` via Inkscape
  (`brew bundle` installs the Inkscape cask from the `Brewfile`).

`design.py` uses only the standard library (`math`); no virtualenv or `pip install` needed.
There are no tests — verification is visual, via `_PREVIEW.svg`/`.png`.

## Architecture

Geometry is defined **once** in `build_shapes()` as a flat list of primitive dicts
(`rrect`, `rect`, `circle`, `vslot`, `keyhole`), then rendered independently to each output
format by `shape_to_svg()` and `shape_to_dxf()`. Adding or changing a feature means editing
`build_shapes()` and, if it's a new primitive type, adding a branch to both render functions.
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
  angle bookkeeping in the `vslot`/`keyhole`/`rrect` DXF branches depends on this.

## Placeholder dimensions

Several constants are explicitly marked `PLACEHOLDER` (`TOP_HOLE_Y`, `BOTTOM_HOLE_Y`, and the
`HOLE_INSET_X` symmetry assumption) pending real measurement of the physical board. When
given actual measurements, update these constants and rerun `mise run build`.
`transistor_clock_manual.pdf` and `IMG_5929.jpeg` are the reference material for those
measurements.

Design intent worth preserving: the reveal margin is uniform on all four sides, and keyholes
sit centered in the left/right margin strips (outside the board's x-range) so a wall screw
can never reach board components.
