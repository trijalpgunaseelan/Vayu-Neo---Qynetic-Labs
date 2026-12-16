#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Bring the placed board in line with the schematic netlist (run in the KiCad 9 chroot).

  python3 tools/sync_board.py [netlist] [board]

1. Every footprint whose library ID differs from the netlist is replaced in place: same position,
   rotation, side; reference and value kept, fields hidden as place_neo.py leaves them.
2. Every pad's net is set from the netlist; pads not in the netlist keep no net.
Prints added/replaced/changed counts in the "<status>  <subsystem>  <message>" form.
"""
import re, sys
from pathlib import Path
import pcbnew

NET = sys.argv[1] if len(sys.argv) > 1 else 'hardware/kicad/vayu-neo.net'
PCB = sys.argv[2] if len(sys.argv) > 2 else 'hardware/kicad/vayu-neo.kicad_pcb'
LIB = 'hardware/kicad/vayu.pretty'


def parse(path):
    s = Path(path).read_text()
    comps = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\).*?\(footprint "([^"]*)"\)', s, re.S):
        comps[m.group(1)] = m.group(2)
    pads = {}
    nets = s[s.index('(nets'):]
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "((?:[^"\\]|\\.)*)"\)(.*?)(?=\(net \(code|\Z)', nets, re.S):
        name = m.group(1).replace('\\"', '"')
        for n in re.finditer(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
            pads[(n.group(1), n.group(2))] = name
    return comps, pads


def main():
    comps, padnet = parse(NET)
    b = pcbnew.LoadBoard(PCB)
    replaced = []
    for f in list(b.GetFootprints()):
        ref = f.GetReference()
        want = comps.get(ref)
        if not want or str(f.GetFPID().GetUniStringLibId()) == want:
            continue
        lib, name = want.split(':', 1)
        if lib != 'Vayu':
            print(f'warning  sync  {ref}: {want} is not in the project library; left as is')
            continue
        new = pcbnew.FootprintLoad(LIB, name)
        new.SetFPID(pcbnew.LIB_ID(lib, name))
        new.SetReference(ref); new.SetValue(f.GetValue())
        new.Reference().SetVisible(False); new.Value().SetVisible(False)
        if f.IsFlipped():
            new.Flip(new.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        new.SetOrientation(f.GetOrientation())
        new.SetPosition(f.GetPosition())
        new.SetPath(f.GetPath())
        for fld in f.GetFields():
            if fld.GetName() not in ('Reference', 'Value', 'Footprint') and not new.HasField(fld.GetName()):
                new.SetField(fld.GetName(), fld.GetText())
        b.Remove(f); b.Add(new)
        replaced.append(ref)
    nets = {n: b.FindNet(n) for n in set(padnet.values())}
    added = 0
    for n, ni in nets.items():
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni; added += 1
    changed = 0
    if replaced:                           # footprints added above come back as proxies: sync on the next run
        b.Save(PCB)
        print(f'passed  sync  replaced {len(replaced)} footprints {replaced}; run again to sync pad nets')
        return
    for f in b.GetFootprints():
        for p in f.Pads():
            want = padnet.get((f.GetReference(), p.GetNumber()))
            cur = p.GetNetname()
            if want is None:
                continue
            if cur != want:
                p.SetNet(nets[want]); changed += 1
    b.Save(PCB)
    print(f'passed  sync  replaced {len(replaced)} footprints {replaced}, {changed} pad nets changed, {added} nets added')


if __name__ == '__main__':
    main()
