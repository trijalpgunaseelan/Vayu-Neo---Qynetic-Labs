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
zone_nets = {z.GetNetCode() for z in b.Zones()}
pads_by_net = collections.defaultdict(list)
for p in b.GetPads():
    if p.GetNetCode() > 0 and p.GetNumber():
        pads_by_net[p.GetNetCode()].append(p)
# Walk pad -> track -> pad clusters (GetConnectedPads alone returns only items touching one anchor).
# Nets that own a zone (GND, power islands) are left to the engine total: zones are not walked here.
skipped = collections.Counter()
for code, pads in pads_by_net.items():
    net = pads[0].GetNet()
    if code in zone_nets:
        skipped[net.GetNetClassName()] += 1
        continue
    seen, clusters = set(), 0
    for p in pads:
        if p.m_Uuid.AsString() in seen:
            continue
        clusters += 1
        seen.add(p.m_Uuid.AsString()); stack = [p]
        while stack:
            it = stack.pop()
            for q in list(cn.GetConnectedTracks(it)) + list(cn.GetConnectedPads(it)):
                u = q.m_Uuid.AsString()
                if u not in seen:
                    seen.add(u); stack.append(q)
    if clusters > 1:
        per_class[net.GetNetClassName()] += clusters - 1; per_net[net.GetNetname()] += clusters - 1
eng = cn.GetUnconnectedCount(True)
res = {'board': board, 'unrouted_total': eng, 'ddr_class_unrouted': per_class.get('DDR', 0),
       'note': 'total from the pcbnew connectivity engine; per-class counts walk pads and tracks for nets without zones',
       'zone_nets_skipped_per_class': dict(skipped), 'non_zone_unrouted': sum(per_class.values()),
       'per_class_non_zone': dict(per_class), 'top_nets_by_pad_cluster': per_net.most_common(25)}
print(f"info  unrouted  {eng} connections unrouted; per class (non-zone nets) {dict(per_class)}; DDR class {per_class.get('DDR', 0)} (lengths ungraded until OI-SRC-02)")
if out:
    json.dump(res, open(out, 'w'), indent=1)
