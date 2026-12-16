#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Write the LPDDR5 315-ball footprint for Vayu Neo.

Geometry: Antmicro lpddr5-testbed (Apache-2.0), footprint
BGA-315_12.4x15mm_Layout15x21_P0.8x0.7mm, used there for Micron MT62F1G32D4DR-031 WT:B:
15 columns at 0.8 mm (X), 21 rows at 0.7 mm (Y), 0.41 mm SMD pads, body 12.4 x 15.0 mm.
Ball names: ROCK 5B+ v1.21 page 14 lettering (rows A..T, V, W, Y, AA, AB; no U), the convention
our schematic symbol uses. Row n of Antmicro (A..T, U, V, W, Y, AA) is row n here.
Cross-check: tools/check_lp5_ballmap.py (311 of 315 balls named by both sources agree).
Body size 12.4 x 15.0 mm matches Micron's 315-ball package listing. Pad diameter and the
DS vs DR package code are [CONFIRM] against the Micron datasheet package drawing (OI-SRC-07).
"""
from pathlib import Path

ROWS = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K", "L", "M", "N", "P", "R", "T",
        "V", "W", "Y", "AA", "AB"]
COLS = 15
PX, PY, PAD = 0.8, 0.7, 0.41
BODY_X, BODY_Y = 12.4, 15.0
CRT = 0.5
NAME = "LPDDR5_FBGA-315_12.4x15mm_P0.8x0.7mm"
OUT = Path(__file__).resolve().parent.parent / "hardware/kicad/vayu.pretty" / f"{NAME}.kicad_mod"


def pads():
    for r, row in enumerate(ROWS):
        for c in range(1, COLS + 1):
            x = (c - 8) * PX
            y = (r - 10) * PY
            yield f"{row}{c}", x, y


def render():
    bx, by = BODY_X / 2, BODY_Y / 2
    cx, cy = bx + CRT, by + CRT
    L = [f'(footprint "{NAME}" (version 20221018) (generator vayu_gen) (layer "F.Cu")',
         '  (descr "LPDDR5 x32 315-ball FBGA 12.4x15 mm, 0.8 x 0.7 mm pitch. Geometry: Antmicro lpddr5-testbed '
         '(Apache-2.0, Micron MT62F1G32D4DR-031). Ball names: ROCK 5B+ v1.21 p14 (Micron MT62F1G32D4DS-031 WT). '
         'Pad size and package code CONFIRM against the Micron drawing (OI-SRC-07)")',
         '  (tags "LPDDR5 BGA 315 Micron MT62F")',
         '  (attr smd)',
         f'  (fp_text reference "REF**" (at 0 {-cy - 0.8:.2f}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
         f'  (fp_text value "{NAME}" (at 0 {cy + 0.8:.2f}) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         # fab outline with a pin-1 chamfer
         f'  (fp_poly (pts (xy {-bx + 1:.3f} {-by:.3f}) (xy {bx:.3f} {-by:.3f}) (xy {bx:.3f} {by:.3f}) (xy {-bx:.3f} {by:.3f}) '
         f'(xy {-bx:.3f} {-by + 1:.3f})) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
         f'  (fp_rect (start {-cx:.3f} {-cy:.3f}) (end {cx:.3f} {cy:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
         # silk: corner marks outside the body, pin-1 corner open with a dot
         ]
    s = 0.15
    for sx in (-1, 1):
        for sy in (-1, 1):
            if sx == -1 and sy == -1:
                continue
            x0, y0 = sx * (bx + s), sy * (by + s)
            L.append(f'  (fp_line (start {x0:.3f} {y0:.3f}) (end {x0 - sx * 1.0:.3f} {y0:.3f}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))')
            L.append(f'  (fp_line (start {x0:.3f} {y0:.3f}) (end {x0:.3f} {y0 - sy * 1.0:.3f}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))')
    L.append(f'  (fp_circle (center {-bx - 0.5:.3f} {-by - 0.5:.3f}) (end {-bx - 0.35:.3f} {-by - 0.5:.3f}) (stroke (width 0.12) (type solid)) (fill solid) (layer "F.SilkS"))')
    for name, x, y in pads():
        L.append(f'  (pad "{name}" smd circle (at {x:.3f} {y:.3f}) (size {PAD} {PAD}) (layers "F.Cu" "F.Paste" "F.Mask"))')
    L.append(")")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    OUT.write_text(render())
    n = sum(1 for _ in pads())
    print(f"passed  footprint  {NAME}: {n} pads, {COLS} x {len(ROWS)} at {PX} x {PY} mm, body {BODY_X} x {BODY_Y} mm")
