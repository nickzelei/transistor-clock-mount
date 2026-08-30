#!/usr/bin/env python3
"""Generates the transistor clock wall-mount bracket as SVG + DXF (inches).

Geometry is built once as a list of primitive shapes, then rendered to both
SVG (for preview) and DXF R12 (for the CNC service) from the same source.
"""

import math
from pathlib import Path
from typing import Literal, TypedDict

# Generated artifacts land here (committed, so diffs are reviewable).
OUTPUT_DIR = Path(__file__).parent / "output"


def mm(v: float) -> float:
    """millimeters -> inches (all geometry in this file is in inches)"""
    return v / 25.4


# ---- Shape primitive types ----
# build_shapes() emits a flat list of these dicts; shape_to_svg()/shape_to_dxf()
# dispatch on the "type" tag. Every coordinate/length is plate-relative inches.
Point = tuple[float, float]


class RRect(TypedDict):
    type: Literal["rrect"]
    x: float
    y: float
    w: float
    h: float
    r: float  # corner radius


class Rect(TypedDict):
    type: Literal["rect"]
    x: float
    y: float
    w: float
    h: float


class Circle(TypedDict):
    type: Literal["circle"]
    cx: float
    cy: float
    r: float


class VSlot(TypedDict):
    type: Literal["vslot"]
    cx: float
    cy: float
    w: float  # slot width, perpendicular to travel
    len: float  # total length including the rounded ends


class Keyhole(TypedDict):
    type: Literal["keyhole"]
    cx: float
    y1: float  # entry-circle center y
    r1: float  # entry-circle radius
    y2: float  # narrow-slot resting-point y (y2 < y1 = slot above entry = gravity-fed)
    r2: float  # narrow-slot radius


Shape = RRect | Rect | Circle | VSlot | Keyhole


# ---- Parameters (inches) ----
# Physical board measures 254 mm x 287 mm.
BOARD_W, BOARD_H = mm(254), mm(287)
# Uniform margin on all four sides for a clean, picture-frame look.
MARGIN = 0.75
MARGIN_LEFT = MARGIN_RIGHT = MARGIN_TOP = MARGIN_BOTTOM = MARGIN
PLATE_W = BOARD_W + MARGIN_LEFT + MARGIN_RIGHT
PLATE_H = BOARD_H + MARGIN_TOP + MARGIN_BOTTOM
PLATE_CORNER_R = 0.375

# Board-relative mounting-hole centers (origin = board top-left, x right, y down).
# Measured 2026-08-29 from the physical board: mm from each hole center to its
# two nearest edges, converted here to inches. The four holes are NOT symmetric
# left-to-right (each has its own edge inset), so every center is given explicitly.
MOUNT_HOLES = {
    "tl": (mm(45), mm(48.5)),
    "tr": (BOARD_W - mm(42), mm(48.5)),
    "bl": (mm(38), BOARD_H - mm(11)),
    "br": (BOARD_W - mm(31.5), BOARD_H - mm(11)),
}

# PCB holes are 4 mm and the kit screws are M4; the plate uses M4-clearance-wide
# vertical slots so the board can shift slightly during hand assembly.
SLOT_WIDTH = mm(4.5)  # ~0.177" M4 clearance (perpendicular to travel)
SLOT_LENGTH = 0.75  # total slot length including rounded ends

CABLE_HOLE_D = 0.5
# Cable pass-through tucked into the board's bottom-left corner: center 0.4" in
# from both the left and bottom edges, so the 0.25"-radius hole stays fully
# inside the board footprint with 0.15" of edge clearance. Not a measured feature.
CABLE_HOLE_BOARD_X = 0.4
CABLE_HOLE_BOARD_Y = BOARD_H - 0.4

# Keyholes sit INSIDE the board frame: same x-columns as the top mount holes
# but with a single symmetric edge inset (not the mount holes' measured
# left/right asymmetry), dropped just below the top holes. Oriented
# entry-circle-DOWN so the plate drops onto the wall screws under gravity and
# the screw shanks ride UP into the narrow resting slots.
KEYHOLE_EDGE_INSET = mm(45)  # board-relative x inset, identical on both sides
KEYHOLE_REST_BELOW_TOP = 0.75  # narrow resting slot this far below the top mount-hole centers
KEYHOLE_ENTRY_D = 0.4
KEYHOLE_SLOT_LEN = 0.55  # entry-circle center sits this far below the resting point
KEYHOLE_SLOT_W = 0.15


def b2p(x: float, y: float) -> Point:
    """board-relative -> plate-relative"""
    return (x + MARGIN_LEFT, y + MARGIN_TOP)


# ---- Geometry primitives (plate-relative inches, y-down) ----
# Each shape is a dict: {"type": ..., ...params}
def build_shapes() -> tuple[list[Shape], dict[str, Point]]:
    shapes: list[Shape] = []

    shapes.append(
        {"type": "rrect", "x": 0.0, "y": 0.0, "w": PLATE_W, "h": PLATE_H, "r": PLATE_CORNER_R}
    )

    tl = b2p(*MOUNT_HOLES["tl"])
    tr = b2p(*MOUNT_HOLES["tr"])
    bl = b2p(*MOUNT_HOLES["bl"])
    br = b2p(*MOUNT_HOLES["br"])
    for cx, cy in (tl, tr, bl, br):
        shapes.append({"type": "vslot", "cx": cx, "cy": cy, "w": SLOT_WIDTH, "len": SLOT_LENGTH})

    cab = b2p(CABLE_HOLE_BOARD_X, CABLE_HOLE_BOARD_Y)
    shapes.append({"type": "circle", "cx": cab[0], "cy": cab[1], "r": CABLE_HOLE_D / 2})

    # Keyholes inside the board frame: symmetric x-inset from the board's side
    # edges, resting slot dropped below the (shared-y) top mount holes, entry
    # circle a further KEYHOLE_SLOT_LEN below that so the shank slots upward
    # under gravity.
    key_rest_yb = MOUNT_HOLES["tl"][1] + KEYHOLE_REST_BELOW_TOP
    key_entry_yb = key_rest_yb + KEYHOLE_SLOT_LEN
    for kx_b in (KEYHOLE_EDGE_INSET, BOARD_W - KEYHOLE_EDGE_INSET):
        kcx, k_entry = b2p(kx_b, key_entry_yb)
        _, k_rest = b2p(kx_b, key_rest_yb)
        shapes.append(
            {
                "type": "keyhole",
                "cx": kcx,
                "y1": k_entry,  # entry circle (lower)
                "r1": KEYHOLE_ENTRY_D / 2,
                "y2": k_rest,  # narrow resting point (upper)
                "r2": KEYHOLE_SLOT_W / 2,
            }
        )

    refpts = {
        "tl": tl,
        "tr": tr,
        "bl": bl,
        "br": br,
        "cable": cab,
        "key_l": b2p(KEYHOLE_EDGE_INSET, key_entry_yb),
        "key_r": b2p(BOARD_W - KEYHOLE_EDGE_INSET, key_entry_yb),
    }
    return shapes, refpts


def keyhole_geometry(
    cx: float, y1: float, r1: float, y2: float, r2: float
) -> tuple[Point, Point, Point, Point]:
    """Single-contour keyhole: entry circle (y1,r1) joined to the narrow slot
    end (y2,r2) by two vertical lines tangent to the small circle. Returns the
    two shoulder points (entry circle meets the tangent lines) then the two
    slot-end points, all in svg y-down coords. Works with the narrow slot
    either below (y2 > y1) or above (y2 < y1) the entry circle. Requires
    r1 > r2."""
    direction = 1.0 if y2 > y1 else -1.0
    shoulder_dy = math.sqrt(r1 * r1 - r2 * r2)
    shoulder_y = y1 + direction * shoulder_dy
    left_shoulder = (cx - r2, shoulder_y)
    right_shoulder = (cx + r2, shoulder_y)
    left_end = (cx - r2, y2)
    right_end = (cx + r2, y2)
    return left_shoulder, right_shoulder, left_end, right_end


# ---- SVG rendering ----
def shape_to_svg(s: Shape) -> str:
    if s["type"] == "rrect":
        return (
            f'<rect x="{s["x"]:.4f}" y="{s["y"]:.4f}" width="{s["w"]:.4f}" height="{s["h"]:.4f}" '
            f'rx="{s["r"]:.4f}" ry="{s["r"]:.4f}" />'
        )
    if s["type"] == "rect":
        return (
            f'<rect x="{s["x"]:.4f}" y="{s["y"]:.4f}" width="{s["w"]:.4f}" height="{s["h"]:.4f}" />'
        )
    if s["type"] == "circle":
        return f'<circle cx="{s["cx"]:.4f}" cy="{s["cy"]:.4f}" r="{s["r"]:.4f}" />'
    if s["type"] == "vslot":
        r = s["w"] / 2
        top = s["cy"] - s["len"] / 2 + r
        bot = s["cy"] + s["len"] / 2 - r
        x0, x1 = s["cx"] - r, s["cx"] + r
        d = (
            f"M {x0:.4f},{top:.4f} A {r:.4f},{r:.4f} 0 0 1 {x1:.4f},{top:.4f} "
            f"L {x1:.4f},{bot:.4f} A {r:.4f},{r:.4f} 0 0 1 {x0:.4f},{bot:.4f} Z"
        )
        return f'<path d="{d}" />'
    if s["type"] == "keyhole":
        ls, rs, lend, rend = keyhole_geometry(s["cx"], s["y1"], s["r1"], s["y2"], s["r2"])
        # sweep 1 (CW on screen) when the narrow slot is below the entry circle,
        # 0 when it's above — keeps the single contour's winding consistent.
        sweep = 1 if s["y2"] > s["y1"] else 0
        d = (
            f"M {ls[0]:.4f},{ls[1]:.4f} "
            f"A {s['r1']:.4f},{s['r1']:.4f} 0 1 {sweep} {rs[0]:.4f},{rs[1]:.4f} "
            f"L {rend[0]:.4f},{rend[1]:.4f} "
            f"A {s['r2']:.4f},{s['r2']:.4f} 0 0 {sweep} {lend[0]:.4f},{lend[1]:.4f} Z"
        )
        return f'<path d="{d}" />'
    raise ValueError(s["type"])


def write_cut_svg(path: str, shapes: list[Shape]) -> None:
    body = "\n  ".join(shape_to_svg(s) for s in shapes)
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}in" height="{PLATE_H}in"
     viewBox="0 0 {PLATE_W} {PLATE_H}">
  <g fill="none" stroke="#000000" stroke-width="0.01">
  {body}
  </g>
</svg>
"""
    with open(path, "w") as f:
        f.write(svg)


def write_preview_svg(path: str, shapes: list[Shape], pts: dict[str, Point]) -> None:
    body = "\n  ".join(shape_to_svg(s) for s in shapes)
    bx, by = b2p(0, 0)
    ref = (
        f'<rect x="{bx:.4f}" y="{by:.4f}" width="{BOARD_W:.4f}" height="{BOARD_H:.4f}" '
        f'fill="none" stroke="#cc0000" stroke-width="0.03" stroke-dasharray="0.08,0.06" />'
    )
    led_band = (
        f'<rect x="{bx + 0.5:.4f}" y="{by + 0.3:.4f}" width="{BOARD_W - 1.0:.4f}" height="1.4" '
        f'fill="#ffdddd" stroke="#cc0000" stroke-width="0.02" opacity="0.5" />'
    )
    led_label = (
        f'<text x="{bx + BOARD_W / 2:.4f}" y="{by + 1.1:.4f}" font-size="0.35" text-anchor="middle" '
        f'fill="#cc0000" stroke="none">LED digit row (approx)</text>'
    )

    labels = []
    for name, (x, y) in [
        ("TOP-L", pts["tl"]),
        ("TOP-R", pts["tr"]),
        ("BOT-L", pts["bl"]),
        ("BOT-R", pts["br"]),
    ]:
        labels.append(
            f'<text x="{x:.4f}" y="{y - 0.3:.4f}" font-size="0.25" text-anchor="middle" '
            f'fill="#0000cc" stroke="none">{name}</text>'
        )
    cab_x, cab_y = pts["cable"]
    labels.append(
        f'<text x="{cab_x:.4f}" y="{cab_y - 0.35:.4f}" font-size="0.22" text-anchor="middle" '
        f'fill="#008800" stroke="none">cable</text>'
    )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}in" height="{PLATE_H}in"
     viewBox="0 0 {PLATE_W} {PLATE_H}">
  <rect x="0" y="0" width="{PLATE_W}" height="{PLATE_H}" fill="#eeeeee" stroke="none"/>
  <g fill="#ffffff" stroke="#000000" stroke-width="0.02">
  {body}
  </g>
  {ref}
  {led_band}
  {led_label}
  {"".join(labels)}
</svg>
"""
    with open(path, "w") as f:
        f.write(svg)


# ---- DXF R12 rendering ----
class DxfWriter:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def add(self, code: int, value: str) -> None:
        self.lines.append(str(code))
        self.lines.append(str(value))

    def line(self, x0: float, y0: float, x1: float, y1: float, layer: str = "CUT") -> None:
        self.add(0, "LINE")
        self.add(8, layer)
        self.add(10, f"{x0:.5f}")
        self.add(20, f"{y0:.5f}")
        self.add(30, "0.0")
        self.add(11, f"{x1:.5f}")
        self.add(21, f"{y1:.5f}")
        self.add(31, "0.0")

    def circle(self, cx: float, cy: float, r: float, layer: str = "CUT") -> None:
        self.add(0, "CIRCLE")
        self.add(8, layer)
        self.add(10, f"{cx:.5f}")
        self.add(20, f"{cy:.5f}")
        self.add(30, "0.0")
        self.add(40, f"{r:.5f}")

    def arc(
        self,
        cx: float,
        cy: float,
        r: float,
        start_deg: float,
        end_deg: float,
        layer: str = "CUT",
    ) -> None:
        self.add(0, "ARC")
        self.add(8, layer)
        self.add(10, f"{cx:.5f}")
        self.add(20, f"{cy:.5f}")
        self.add(30, "0.0")
        self.add(40, f"{r:.5f}")
        self.add(50, f"{start_deg:.5f}")
        self.add(51, f"{end_deg:.5f}")

    def text(self) -> str:
        # fmt: off
        # DXF is a flat stream of (group-code, value) pairs; keep them paired per line.
        header = ["0", "SECTION", "2", "HEADER",
                  "9", "$INSUNITS", "70", "1",  # 1 = inches
                  "0", "ENDSEC",
                  "0", "SECTION", "2", "TABLES",
                  "0", "TABLE", "2", "LAYER", "70", "1",
                  "0", "LAYER", "2", "CUT", "70", "0", "62", "7", "6", "CONTINUOUS",
                  "0", "ENDTAB",
                  "0", "ENDSEC",
                  "0", "SECTION", "2", "ENTITIES"]
        footer = ["0", "ENDSEC", "0", "EOF"]
        # fmt: on
        return "\n".join(header + self.lines + footer) + "\n"


def flip_y(y: float) -> float:
    """SVG uses y-down; DXF/CAD convention is y-up. Flip so 'up' stays up."""
    return PLATE_H - y


def shape_to_dxf(s: Shape, w: DxfWriter) -> None:
    if s["type"] == "rrect" or s["type"] == "rect":
        x, y, ww, hh = s["x"], s["y"], s["w"], s["h"]
        r = s["r"] if s["type"] == "rrect" else 0.0
        x0, x1 = x, x + ww
        y0, y1 = y, y + hh  # y0 = top (svg), y1 = bottom (svg)
        if r <= 0:
            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            for i in range(4):
                ax, ay = corners[i]
                bx, by = corners[(i + 1) % 4]
                w.line(ax, flip_y(ay), bx, flip_y(by))
        else:
            # Rounded rect: 4 straight edges + 4 corner arcs (svg y-down coords, flipped at emit time)
            w.line(x0 + r, flip_y(y0), x1 - r, flip_y(y0))
            w.line(x1, flip_y(y0 + r), x1, flip_y(y1 - r))
            w.line(x1 - r, flip_y(y1), x0 + r, flip_y(y1))
            w.line(x0, flip_y(y1 - r), x0, flip_y(y0 + r))
            # Corner arcs: DXF angles are CCW in standard (now y-up) coordinates.
            w.arc(x1 - r, flip_y(y0 + r), r, 0, 90)  # top-right
            w.arc(x0 + r, flip_y(y0 + r), r, 90, 180)  # top-left
            w.arc(x0 + r, flip_y(y1 - r), r, 180, 270)  # bottom-left
            w.arc(x1 - r, flip_y(y1 - r), r, 270, 360)  # bottom-right
        return
    if s["type"] == "circle":
        w.circle(s["cx"], flip_y(s["cy"]), s["r"])
        return
    if s["type"] == "vslot":
        r = s["w"] / 2
        cx, cy = s["cx"], s["cy"]
        top = cy - s["len"] / 2 + r  # svg-y of top arc center
        bot = cy + s["len"] / 2 - r  # svg-y of bottom arc center
        x0, x1 = cx - r, cx + r
        # straight sides
        w.line(x0, flip_y(top), x0, flip_y(bot))
        w.line(x1, flip_y(bot), x1, flip_y(top))
        # end caps (half circles) in flipped (y-up) coords
        w.arc(
            cx, flip_y(top), r, 0, 180
        )  # top cap (svg-up = flipped-y up = angles 0-180 is upper half)
        w.arc(cx, flip_y(bot), r, 180, 360)  # bottom cap
        return
    if s["type"] == "keyhole":
        cx, y1, r1, y2, r2 = s["cx"], s["y1"], s["r1"], s["y2"], s["r2"]
        ls, rs, lend, rend = keyhole_geometry(cx, y1, r1, y2, r2)
        c1 = (cx, flip_y(y1))
        c2 = (cx, flip_y(y2))
        ls_f, rs_f = (ls[0], flip_y(ls[1])), (rs[0], flip_y(rs[1]))
        lend_f, rend_f = (lend[0], flip_y(lend[1])), (rend[0], flip_y(rend[1]))

        def ang(center: Point, pt: Point) -> float:
            return math.degrees(math.atan2(pt[1] - center[1], pt[0] - center[0])) % 360

        # straight sides, tangent to the small circle
        w.line(*ls_f, *lend_f)
        w.line(*rend_f, *rs_f)
        # DXF arcs sweep CCW from start to end. The entry-circle cap is the
        # major arc away from the slot; the slot cap is the semicircle away
        # from the entry circle. Swapping start/end args flips which half each
        # sweep covers, so the two orientations mirror each other.
        if y2 > y1:
            # narrow slot below the entry circle (svg y-down)
            w.arc(c1[0], c1[1], r1, ang(c1, rs_f), ang(c1, ls_f))
            w.arc(c2[0], c2[1], r2, ang(c2, lend_f), ang(c2, rend_f))
        else:
            # narrow slot above the entry circle (gravity-fed): mirror image
            w.arc(c1[0], c1[1], r1, ang(c1, ls_f), ang(c1, rs_f))
            w.arc(c2[0], c2[1], r2, ang(c2, rend_f), ang(c2, lend_f))
        return
    raise ValueError(s["type"])


def write_dxf(path: str, shapes: list[Shape]) -> None:
    w = DxfWriter()
    for s in shapes:
        shape_to_dxf(s, w)
    with open(path, "w") as f:
        f.write(w.text())


if __name__ == "__main__":
    shapes, pts = build_shapes()
    OUTPUT_DIR.mkdir(exist_ok=True)
    write_cut_svg(str(OUTPUT_DIR / "transistor_clock_mount_CUT.svg"), shapes)
    write_preview_svg(str(OUTPUT_DIR / "transistor_clock_mount_PREVIEW.svg"), shapes, pts)
    write_dxf(str(OUTPUT_DIR / "transistor_clock_mount.dxf"), shapes)
    print(f"Plate size: {PLATE_W}in x {PLATE_H}in")
    print(f"Wrote CUT.svg, PREVIEW.svg, and .dxf to {OUTPUT_DIR}/")
