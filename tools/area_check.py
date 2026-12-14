#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Floorplan area budget from the staged board: courtyard area per footprint (front courtyard, else bounding box)
against the 100 x 72 mm outline, with the large parts listed. Run inside the KiCad 9 chroot (pcbnew module).
   tools/kicad9_chroot.sh python3 tools/area_check.py hardware/kicad/vayu-neo.kicad_pcb"""
import json, sys, pathlib
import pcbnew
repo = pathlib.Path(__file__).resolve().parent.parent
b = pcbnew.LoadBoard(sys.argv[1])
mm2 = lambda a: a / 1e12
rows = []
for f in b.GetFootprints():
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    a = mm2(cy.Area()) if cy.OutlineCount() else 0
    bb = f.GetBoundingBox(False)
    if a <= 0: a = bb.GetWidth() * bb.GetHeight() / 1e12
    rows.append((f.GetReference(), f.GetValue(), round(a, 2), round(bb.GetWidth() / 1e6, 2), round(bb.GetHeight() / 1e6, 2)))
board = 100 * 72
total = sum(r[2] for r in rows)
big = sorted(rows, key=lambda r: -r[2])[:20]
passives = sum(r[2] for r in rows if r[0][:1] in 'RCL' and r[0][1:2].isdigit())
out = dict(board_mm2=board, two_sides_mm2=2 * board, footprints=len(rows), courtyard_total_mm2=round(total, 1),
           passives_mm2=round(passives, 1), utilisation_one_side=round(total / board, 3),
           utilisation_two_sides=round(total / (2 * board), 3), largest=[dict(ref=r[0], value=r[1], mm2=r[2], w=r[3], h=r[4]) for r in big])
(repo / 'docs/evidence/stage5-area-budget.json').write_text(json.dumps(out, indent=1) + '\n')
print(f"info  area  {len(rows)} footprints, courtyard total {total:.0f} mm2 = {100 * total / board:.0f} % of one side, "
      f"{100 * total / (2 * board):.0f} % of two sides (100 x 72 mm)")
for r in big[:12]: print(f"info  area  {r[0]:7} {r[2]:7.1f} mm2  {r[3]} x {r[4]} mm  {r[1][:40]}")
