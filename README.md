# CNC-cut Transistor Clock Mount Plate

A parametric generator for a single laser/CNC-cut wall-mount plate that
holds a "transistor clock" PCB from [kabtronics](https://kabtronics.com) in a picture-frame reveal.

<p align="center">
  <img src="docs/clock_mounted.jpeg" alt="Transistor clock mounted on the wall plate" height="420">
  <img src="docs/mount.jpeg" alt="The cut mount plate, showing keyholes, mount holes, and cable pass-through" height="420">
</p>

The finished clock on the wall (left), and the bare cut plate (right). The plate can
be cut from any sheet material; this one is anodized aluminum. You can see
the two keyholes for the wall screws, the four M4 standoff holes, and the cable
pass-through in the bottom-left corner.

`design.py` is the only source file. It builds the plate geometry once and emits
three artifacts into `output/` (committed, so layout changes show up in diffs):

- `transistor_clock_mount_CUT.svg` — cut lines only, for the cutting service.
- `transistor_clock_mount_PREVIEW.svg` — the same shapes plus reference overlays
  (board outline, LED digit band, point labels) for sanity-checking placement.
- `transistor_clock_mount.dxf` — hand-written DXF R12 (inches) for CAD/CNC.

All geometry is in **inches**. Reference material (the manual PDF, a photo of the
assembled clock) lives in `docs/`.

## Setup

[`mise`](https://mise.jdx.dev/) provisions the toolchain (`python`, `uv`, `ruff`,
`ty`), pinned in `mise.toml`:

```sh
mise install
```

`design.py` uses only the Python standard library, so `uv run` needs no lockfile
or `pip install`.

## Commands

| Command | What it does |
| --- | --- |
| `mise run build` | Run `design.py`, regenerating the two SVGs and the DXF in `output/` (creates `output/` if missing). |
| `mise run lint` | `ruff format --check` + `ruff check` on `design.py`. |
| `mise run fmt` | `ruff format` + `ruff check --fix` on `design.py`. |
| `mise run typecheck` | `ty check design.py` (kept separate from `lint`; `ty` is pre-1.0). |
| `mise run preview` | Rasterize the preview SVG to `output/..._PREVIEW.png` via Inkscape (`brew bundle` installs it from the `Brewfile`). |

There are no tests — verification is visual, via the preview SVG/PNG, plus `ty`
for types.

## Editing the design

Tunable parameters (board size, margins, mount-hole centers, cable pass-through)
are constants near the top of `design.py`. Change them, run `mise run build`, and
review the diff in `output/`. See `CLAUDE.md` for architecture notes and the
coordinate-system conventions.
