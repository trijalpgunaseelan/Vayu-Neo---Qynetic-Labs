#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Placement check: distance from each decoupling capacitor to the nearest IC power pin on the same net.

A capacitor counts as decoupling for an IC when one pad shares a non-ground net with that IC and the other
pad is on a ground net. Run in the KiCad 9 chroot:  python3 tools/decap_distance.py [board]
Writes docs/evidence/stage5-decap-distance.json.
"""
import json, math, sys
import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else 'hardware/kicad/vayu-neo.kicad_pcb'
OUT = 'docs/evidence/stage5-decap-distance.json'
# Placement guideline (engineering judgement; [CONFIRM] against the RK3588 hardware design guide, OI-SRC-03):
# high-frequency caps (0201/0402) within 6 mm of a ball on their rail at the BGAs, 8 mm at other ICs;
# bulk caps (0603 and larger) within 15 mm. Distance is in plan view, either side of the board.
BGA = ('U400', 'U500', 'U501')
def limit(ic, fpid):
    if not any(k in fpid for k in ('0201', '0402')):
        return 15.0
    return 6.0 if ic in BGA else 8.0

b = pcbnew.LoadBoard(BOARD)
ics = {}
for f in b.GetFootprints():
    r = f.GetReference()
    # ICs, M.2 sockets (loads for their 3.3 V caps) and buck inductors (output caps sit at the inductor)
    if r.startswith('U') or r in ('J700', 'J701', 'J801') or (
            r.startswith('L') and any(k in f.GetFPIDAsString() for k in ('XAL5030', 'L_1210', 'L_1008'))):
        for q in f.Pads():
            n = q.GetNetname()
            if n and not n.upper().startswith('GND'):
                p = q.GetPosition()
                ics.setdefault(n, []).append((r, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), f.IsFlipped()))
rows = []
for f in b.GetFootprints():
    r = f.GetReference()
    if not r.startswith('C') or len([q for q in f.Pads() if q.GetNumber()]) != 2:
        continue
    nets = [q.GetNetname() for q in f.Pads() if q.GetNumber()]
    gnd = [n for n in nets if n.upper().startswith('GND')]
    pwr = [n for n in nets if n and not n.upper().startswith('GND')]
    if len(gnd) != 1 or len(pwr) != 1 or pwr[0] not in ics:
        continue
    p = f.GetPosition(); x, y = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
    best = min(ics[pwr[0]], key=lambda t: (t[1] - x) ** 2 + (t[2] - y) ** 2)
    d = math.hypot(best[1] - x, best[2] - y)
    lim = limit(best[0], f.GetFPIDAsString())
    rows.append({'cap': r, 'net': pwr[0], 'ic': best[0], 'dist_mm': round(d, 2), 'limit_mm': lim,
                 'same_side': f.IsFlipped() == best[3], 'ok': d <= lim})
bad = [r for r in rows if not r['ok']]
by_ic = {}
for r in rows:
    s = by_ic.setdefault(r['ic'], {'caps': 0, 'over': 0, 'max_mm': 0.0})
    s['caps'] += 1; s['over'] += (not r['ok']); s['max_mm'] = max(s['max_mm'], r['dist_mm'])
json.dump({'board': BOARD, 'caps': len(rows), 'over_limit': len(bad), 'by_ic': by_ic, 'rows': rows},
          open(OUT, 'w'), indent=1)
st = 'passed' if not bad else 'FAILED'
print(f'{st}  decap  {len(rows)} decoupling caps, {len(bad)} beyond limit (0201/0402: 6 mm at BGAs, 8 mm elsewhere; bulk 15 mm)')
for ic, s in sorted(by_ic.items(), key=lambda kv: -kv[1]['over'])[:12]:
    print(f"info  decap  {ic}: {s['caps']} caps, {s['over']} over, max {s['max_mm']:.1f} mm")
