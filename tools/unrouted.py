#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Count unrouted connections per net class with the pcbnew connectivity engine (kicad-cli DRC JSON stops
listing at 499). Run in the KiCad 9 chroot:  python3 tools/unrouted.py [board] [out.json]"""
import collections, json, sys
import pcbnew

board = sys.argv[1] if len(sys.argv) > 1 else 'hardware/kicad/vayu-neo.kicad_pcb'
out = sys.argv[2] if len(sys.argv) > 2 else None
b = pcbnew.LoadBoard(board)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
cn = b.GetConnectivity()
DRAM = ('U500', 'U501')
per_class, per_net = collections.Counter(), collections.Counter()
pads_by_net = collections.defaultdict(list)
for p in b.GetPads():
    if p.GetNetCode() > 0 and p.GetNumber():
        pads_by_net[p.GetNetCode()].append(p)
total = 0
for code, pads in pads_by_net.items():
    seen, clusters = set(), 0
    for p in pads:
        if id(p) in seen or p.m_Uuid.AsString() in seen:
            continue
        clusters += 1
        seen.add(p.m_Uuid.AsString())
        for q in cn.GetConnectedPads(p):
            seen.add(q.m_Uuid.AsString())
    k = clusters - 1
    if k > 0:
        net = pads[0].GetNet()
        per_class[net.GetNetClassName()] += k; per_net[net.GetNetname()] += k; total += k
eng = cn.GetUnconnectedCount(True)
res = {'board': board, 'unrouted_total': eng, 'ddr_class_unrouted': per_class.get('DDR', 0),
       'note': 'total from the pcbnew connectivity engine; DDR count from pad clusters (DDR nets have no zones)',
       'top_nets_by_pad_cluster': per_net.most_common(25)}
print(f"info  unrouted  {eng} connections unrouted; DDR class {per_class.get('DDR', 0)} (lengths ungraded until OI-SRC-02)")
if out:
    json.dump(res, open(out, 'w'), indent=1)
