#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Create hardware/kicad/vayu-neo.kicad_pcb: outline, 8-layer stack-up, and every footprint from the
netlist with its pad nets, staged in a grid BELOW the board outline for placement (Stage 5).

Runs under KiCad 9 Python (pcbnew), e.g. in the Ubuntu 25.10 chroot:
  chroot /opt/questing bash -c "cd /work && python3 tools/gen_pcb.py /work/neo.net"
Refuses to overwrite an existing board (placement work must never be lost): move it to archive/ first.
"""
import os
import re
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_netlist import find, field, parse  # noqa: E402

OUT = ROOT / "hardware/kicad/vayu-neo.kicad_pcb"
W, H = 100.0, 72.0  # Pico-ITX outline (spec 01, Board)
# stack-up proposal (docs/04-stackup-rules.md): name, type, thickness mm, er
STACK = [("F.Cu", "copper", 0.035), ("PP1", "prepreg", 0.100), ("In1.Cu", "copper", 0.0152),
         ("C1", "core", 0.130), ("In2.Cu", "copper", 0.0152), ("PP2", "prepreg", 0.130),
         ("In3.Cu", "copper", 0.0152), ("C2", "core", 0.6886), ("In4.Cu", "copper", 0.0152),
         ("PP3", "prepreg", 0.130), ("In5.Cu", "copper", 0.0152), ("C3", "core", 0.130),
         ("In6.Cu", "copper", 0.0152), ("PP4", "prepreg", 0.100), ("B.Cu", "copper", 0.035)]
LAYER_NAMES = {"In1.Cu": "GND1", "In2.Cu": "SIG2", "In3.Cu": "GND3", "In4.Cu": "PWR4",
               "In5.Cu": "SIG5", "In6.Cu": "GND6"}

HEADER = """(kicad_pcb (version 20240108) (generator "vayu_neo_gen_pcb") (generator_version "9.0")
  (general (thickness 1.6) (legacy_teardrops no))
  (paper "A3")
  (title_block (title "Vayu Neo") (date "2026-12-14") (rev "A0") (company "Qynetic Labs Private Limited"))
  (layers
    (0 "F.Cu" signal) (1 "In1.Cu" power "GND1") (2 "In2.Cu" signal "SIG2") (3 "In3.Cu" power "GND3")
    (4 "In4.Cu" power "PWR4") (5 "In5.Cu" signal "SIG5") (6 "In6.Cu" power "GND6") (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive") (33 "F.Adhes" user "F.Adhesive") (34 "B.Paste" user) (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments") (44 "Edge.Cuts" user)
    (45 "Margin" user) (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user) (49 "F.Fab" user))
  (setup
    (stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.015) (epsilon_r 3.8))
@@STACK@@
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.015) (epsilon_r 3.8))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "ENIG") (dielectric_constraints yes))
    (pad_to_mask_clearance 0)
    (allow_soldermask_bridges_in_footprints no))
  (net 0 "")
  (gr_rect (start 0 0) (end @@W@@ @@H@@) (stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts"))
  (gr_text "VAYU NEO rev A0 | RK3588 | 8L | 2026-12" (at 50 69 0) (layer "F.SilkS")
    (effects (font (size 1 1) (thickness 0.15))))
)
"""


def stack_text():
    out, n = [], 0
    for name, kind, t in STACK:
        if kind == "copper":
            out.append(f'      (layer "{name}" (type "copper") (thickness {t}))')
        else:
            n += 1
            out.append(f'      (layer "dielectric {n}" (type "{kind}") (thickness {t}) (material "FR4") '
                       f'(epsilon_r 4.3) (loss_tangent 0.02))')
    return "\n".join(out)


def fp_lib_dirs():
    dirs = {"Vayu": ROOT / "hardware/kicad/vayu.pretty"}
    base = Path("/usr/share/kicad/footprints")
    for d in base.glob("*.pretty"):
        dirs[d.stem] = d
    return dirs


def main():
    if OUT.exists():
        sys.exit(f"failed  pcb  {OUT} exists; move it to archive/ before regenerating")
    total = sum(t for _, _, t in STACK) + 0.03
    text = HEADER.replace("@@STACK@@", stack_text()).replace("@@W@@", str(W)).replace("@@H@@", str(H))
    tmp = OUT.with_suffix(".tmp.kicad_pcb")
    tmp.write_text(text)
    board = pcbnew.LoadBoard(str(tmp))
    tmp.unlink()
    root = parse(open(sys.argv[1]).read())
    nets = {}
    pad_net = {}
    for n in find(find(root, "nets")[0], "net"):
        name = field(n, "name")
        for x in find(n, "node"):
            pad_net[(field(x, "ref"), field(x, "pin"))] = name
    for name in sorted(set(pad_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    libs = fp_lib_dirs()
    comps = []
    for c in find(find(root, "components")[0], "comp"):
        props = {field(pr, "name") for pr in find(c, "property")}
        comps.append((field(c, "ref"), field(c, "value"), field(c, "footprint"), "dnp" in props, "exclude_from_bom" in props))
    comps.sort(key=lambda r: (re.sub(r"\d", "", r[0]), int(re.sub(r"\D", "", r[0]) or 0)))
    x, y, rowh, missing = 0.0, H + 10.0, 0.0, []
    for ref, val, fpid, dnp, no_bom in comps:
        lib, name = fpid.split(":")
        fp = pcbnew.FootprintLoad(str(libs[lib]), name)
        if fp is None:
            missing.append(fpid)
            continue
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetFPIDAsString(fpid)
        fp.SetDNP(dnp)                    # footprint attributes follow the schematic symbol (schematic parity)
        fp.SetExcludedFromBOM(no_bom)
        for pad in fp.Pads():
            net = pad_net.get((ref, pad.GetNumber()))
            if net:
                pad.SetNet(nets[net])
        bb = fp.GetBoundingBox(False)
        w, h = pcbnew.ToMM(bb.GetWidth()) + 1.0, pcbnew.ToMM(bb.GetHeight()) + 1.0
        if x + w > 300.0:
            x, y, rowh = 0.0, y + rowh, 0.0
        pos = fp.GetPosition()  # anchor may be off-centre (pin 1): place the bounding box, not the anchor
        dx, dy = pcbnew.ToMM(pos.x - bb.GetX()), pcbnew.ToMM(pos.y - bb.GetY())
        fp.SetPosition(pcbnew.VECTOR2I_MM(x + 0.5 + dx, y + 0.5 + dy))
        x += w
        rowh = max(rowh, h)
        board.Add(fp)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(pcbnew.FromMM(1.6))
    mm = pcbnew.FromMM  # board-wide floors = JLC capability (kicad_dru holds the per-class values)
    ds.m_MinClearance = mm(0.0762)       # 3 mil, BGA fan-out only (kicad_dru holds 3.5 mil elsewhere)
    ds.m_TrackMinWidth = mm(0.0762)
    ds.m_MinThroughDrill = mm(0.15)
    ds.m_ViasMinSize = mm(0.25)
    ds.m_ViasMinAnnularWidth = mm(0.05)
    ds.m_HoleClearance = mm(0.089)
    ds.m_HoleToHoleMin = mm(0.2)
    ds.m_CopperEdgeClearance = mm(0.2)   # floor for the J900 vendor-pattern exception; kicad_dru holds 0.3 mm elsewhere
    ds.m_MicroViasMinSize = mm(0.2)
    ds.m_MicroViasMinDrill = mm(0.1)
    board.Save(str(OUT))
    import gen_neo  # the save above rewrote the project file with the Default net class only
    gen_neo.apply_netclasses()
    print(f"{'passed' if not missing else 'failed'}  pcb  {len(comps) - len(missing)} footprints staged below a "
          f"{W:g} x {H:g} mm outline, {len(nets)} nets, stack {total:.3f} mm, {len(missing)} missing")
    for m in missing[:10]:
        print(f"error  pcb  footprint not found: {m}")


if __name__ == "__main__":
    main()
