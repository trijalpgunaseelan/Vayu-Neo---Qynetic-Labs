#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Re-place bottom-side parts under the LPDDR5 ball fields once the real footprint is in (run in the KiCad 9 chroot).

  python3 tools/place_dram_decaps.py [--shift-x MM]

Through via-in-pad fan-out (docs/04) exits at every used DRAM ball on the bottom, so no bottom part may put
copper over a via of another net. Steps:
1. Optionally move U500/U501 by --shift-x (top side courtyards are checked; the move is refused on overlap).
2. Lift every bottom two-pad passive whose courtyard touches a DRAM ball field (+0.3 mm).
3. 0201/0402 decoupling caps of the DRAM rails go across an adjacent rail/GND ball pair (X or Y, 0 or 90 deg),
   each pad within 0.15 mm of its own net's ball, no pad within 0.25 mm of another net's ball.
4. Everything else lifted goes to the nearest free bottom spot outside the DRAM and SoC ball fields
   (top side if the bottom is full).
Writes docs/evidence/stage5-dram-decaps.json.
"""
import json, math, sys
import numpy as np
import pcbnew

PCB = 'hardware/kicad/vayu-neo.kicad_pcb'
DRAM = ('U500', 'U501'); SOC = 'U400'
G = 0.1; GAP = 0.1; EDGE = 0.5
mm = lambda v: pcbnew.FromMM(float(v)); tomm = pcbnew.ToMM

b = pcbnew.LoadBoard(PCB)
bb = b.GetBoardEdgesBoundingBox()
W, H = tomm(bb.GetWidth()), tomm(bb.GetHeight())
NX, NY = int(math.ceil(W / G)) + 1, int(math.ceil(H / G)) + 1
fps = {f.GetReference(): f for f in b.GetFootprints()}
shift = float(sys.argv[sys.argv.index('--shift-x') + 1]) if '--shift-x' in sys.argv else 0.0


def cells(x0, y0, x1, y1):
    i0, j0 = max(0, int(math.floor(x0 / G))), max(0, int(math.floor(y0 / G)))
    i1, j1 = min(NX, int(math.ceil(x1 / G))), min(NY, int(math.ceil(y1 / G)))
    return slice(j0, j1), slice(i0, i1)


def crt(f):
    f.BuildCourtyardCaches()
    ps = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    if ps.OutlineCount():
        r = ps.BBox()
    else:
        r = f.GetBoundingBox(False, False)
    return tomm(r.GetLeft()), tomm(r.GetTop()), tomm(r.GetRight()), tomm(r.GetBottom())


def overlaps(a, c):
    return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]


# 1. shift the DRAM packages
if shift:
    for r in DRAM:
        f = fps[r]; f.Move(pcbnew.VECTOR2I(mm(shift), 0))
    for r in DRAM:
        a = crt(fps[r])
        for o, g in fps.items():
            if o == r or g.IsFlipped() or o in DRAM:
                continue
            if overlaps(a, crt(g)):
                raise SystemExit(f'FAILED  place  shifting {r} by {shift} mm overlaps {o} on top')

# ball fields
def field(f):
    xs = [tomm(p.GetPosition().x) for p in f.Pads()]; ys = [tomm(p.GetPosition().y) for p in f.Pads()]
    return min(xs) - 0.3, min(ys) - 0.3, max(xs) + 0.3, max(ys) + 0.3

fields = {r: field(fps[r]) for r in DRAM + (SOC,)}
netpads = {}
for f in b.GetFootprints():
    for p in f.Pads():
        netpads[p.GetNetname()] = netpads.get(p.GetNetname(), 0) + 1
balls = []   # (x, y, net, package) of every used ball on the SoC and DRAM: each carries a via on the bottom
for r in DRAM + (SOC,):
    for p in fps[r].Pads():
        n = p.GetNetname()
        if n and not n.startswith('unconnected-') and netpads.get(n, 0) >= 2:
            balls.append((tomm(p.GetPosition().x), tomm(p.GetPosition().y), n, r))
ball_xy = np.array([(x, y) for x, y, _, _ in balls]); ball_net = [n for _, _, n, _ in balls]

# 2. lift bottom passives on the DRAM fields
def two_pad(f):
    return sum(1 for p in f.Pads() if p.GetNumber()) == 2 and f.GetReference()[0] in 'CRL'

lift = [r for r, f in fps.items() if f.IsFlipped() and two_pad(f)
        and any(overlaps(crt(f), fields[d]) for d in DRAM)]
occ = {'T': np.zeros((NY, NX), bool), 'B': np.zeros((NY, NX), bool)}
ox, oy = tomm(bb.GetLeft()), tomm(bb.GetTop())
for r, f in fps.items():
    if r in lift:
        continue
    x0, y0, x1, y1 = crt(f)
    side = 'B' if f.IsFlipped() else 'T'
    occ[side][cells(x0 - ox, y0 - oy, x1 - ox, y1 - oy)] = True
    for p in f.Pads():
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            q = p.GetBoundingBox(); other = 'T' if side == 'B' else 'B'
            occ[other][cells(tomm(q.GetLeft()) - ox - 0.3, tomm(q.GetTop()) - oy - 0.3,
                             tomm(q.GetRight()) - ox + 0.3, tomm(q.GetBottom()) - oy + 0.3)] = True
fmask = np.zeros((NY, NX), bool)
for r, (x0, y0, x1, y1) in fields.items():
    fmask[cells(x0 - ox, y0 - oy, x1 - ox, y1 - oy)] = True


def owner_rail(f):
    nets = [p.GetNetname() for p in f.Pads() if p.GetNumber()]
    return next((n for n in nets if n != 'GND'), None) if 'GND' in nets else None


def state(f, side, rot, x, y):
    if f.IsFlipped() != (side == 'B'):
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(rot)
    f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))


def commit(f, side):
    x0, y0, x1, y1 = crt(f)
    occ[side][cells(x0 - ox, y0 - oy, x1 - ox, y1 - oy)] = True


# aligned sites: every rail ball with a GND neighbour. DRAM 0.8 x 0.7 mm: X or Y pairs (0/90 deg).
# SoC 0.65 mm: X or Y pairs for 0201, exact 45 deg diagonals for 0402 (0.92 mm, pads 0.96 mm apart).
PITCH = {'U500': (0.8, 0.7), 'U501': (0.8, 0.7), SOC: (0.65, 0.65)}
by_pos = {(round(x, 3), round(y, 3)): (n, r) for x, y, n, r in balls}
sites = {}
for (x, y), (n, pkg) in by_pos.items():
    if n == 'GND':
        continue
    px, py = PITCH[pkg]
    nb = [(px, 0), (-px, 0), (0, py), (0, -py)]
    if pkg == SOC:
        nb += [(px, py), (-px, -py), (px, -py), (-px, py)]
    for dx, dy in nb:
        g = (round(x + dx, 3), round(y + dy, 3))
        if by_pos.get(g, (None,))[0] == 'GND':
            sites.setdefault(n, []).append(((x + g[0]) / 2, (y + g[1]) / 2, math.degrees(math.atan2(dy, dx)), (x, y), g))
used_sites = set()


def try_aligned(f, rail, near):
    for cx, cy, ang, rp, gp in sorted(sites.get(rail, []), key=lambda t: (t[0] - near[0]) ** 2 + (t[1] - near[1]) ** 2):
        key = (round(cx, 3), round(cy, 3))
        if key in used_sites:
            continue
        for rot in (ang, ang + 180):
            state(f, 'B', rot % 360, cx, cy)
            ok = True
            for p in f.Pads():
                if not p.GetNumber():
                    continue
                q = (tomm(p.GetPosition().x), tomm(p.GetPosition().y))
                tgt = gp if p.GetNetname() == 'GND' else rp
                if math.hypot(q[0] - tgt[0], q[1] - tgt[1]) > 0.15:
                    ok = False; break
                d = np.hypot(ball_xy[:, 0] - q[0], ball_xy[:, 1] - q[1])
                for k in np.nonzero(d < 0.25 + max(tomm(p.GetSize().x), tomm(p.GetSize().y)) / 2)[0]:
                    if ball_net[k] != p.GetNetname():
                        ok = False; break
                if not ok:
                    break
            if not ok:
                continue
            x0, y0, x1, y1 = crt(f)
            # courtyards of aligned caps may cross balls; they must not overlap other parts
            if occ['B'][cells(x0 - ox, y0 - oy, x1 - ox, y1 - oy)].any():
                continue
            commit(f, 'B'); used_sites.add(key)
            return True
    return False


def best(f, side, tx, ty, do_commit=True):
    res = None
    for rot in (0, 90):
        state(f, side, rot, tx, ty)
        x0, y0, x1, y1 = crt(f); px, py = tomm(f.GetPosition().x), tomm(f.GetPosition().y)
        x0, y0, x1, y1 = x0 - px, y0 - py, x1 - px, y1 - py
        wc = int(math.ceil((x1 - x0 + GAP) / G)); hc = int(math.ceil((y1 - y0 + GAP) / G))
        o = occ[side] | fmask
        e = int(math.ceil(EDGE / G)); o = o.copy(); o[:e, :] = o[-e:, :] = True; o[:, :e] = o[:, -e:] = True
        I = np.zeros((NY + 1, NX + 1), np.int32); I[1:, 1:] = o.cumsum(0).cumsum(1)
        S = I[hc:, wc:] - I[:-hc, wc:] - I[hc:, :-wc] + I[:-hc, :-wc]
        free = S == 0
        if not free.any():
            continue
        gx = np.arange(free.shape[1]) * G + ox - x0 + GAP / 2
        gy = np.arange(free.shape[0]) * G + oy - y0 + GAP / 2
        d2 = (gy[:, None] + (y0 + y1) / 2 - ty) ** 2 + (gx[None, :] + (x0 + x1) / 2 - tx) ** 2
        d2 = np.where(free, d2, np.inf)
        j, i = np.unravel_index(np.argmin(d2), d2.shape)
        if res is None or d2[j, i] < res[0]:
            res = (d2[j, i], rot, float(gx[i]), float(gy[j]))
    if res is None:
        return None
    if do_commit:
        state(f, side, res[1], res[2], res[3]); commit(f, side)
    return math.sqrt(res[0])


# 3./4. place: DRAM 0201/0402 first (aligned), then the rest nearest to where they were
rep = {'shift_x_mm': shift, 'lifted': len(lift), 'aligned': [], 'moved': {}, 'failed': []}
orig = {r: (tomm(fps[r].GetPosition().x), tomm(fps[r].GetPosition().y)) for r in lift}
dram_rails = {n for n in ball_net if n != 'GND'}   # SoC and DRAM rails
small = lambda f: any(k in f.GetFPIDAsString() for k in ('0201', '0402'))
order = sorted(lift, key=lambda r: (not (small(fps[r]) and owner_rail(fps[r]) in dram_rails), r))
for r in order:
    f = fps[r]; rail = owner_rail(f)
    if small(f) and rail in dram_rails and try_aligned(f, rail, orig[r]):
        rep['aligned'].append(r); continue
    tx, ty = orig[r]
    if rail in dram_rails:   # nearest DRAM package centre for its rail
        tx, ty = min(((tomm(fps[d].GetPosition().x), tomm(fps[d].GetPosition().y)) for d in DRAM),
                     key=lambda c: (c[0] - tx) ** 2 + (c[1] - ty) ** 2)
    tall = any(k in f.GetFPIDAsString() for k in ('1210', '1206'))
    cand = [(d + (0.0 if sd == 'B' else 0.5), sd) for sd in ('B', 'T')
            if not (sd == 'B' and tall) for d in [best(f, sd, tx, ty, do_commit=False)] if d is not None]
    dist = best(f, min(cand)[1], tx, ty) if cand else None
    if dist is None:
        rep['failed'].append(r)
    else:
        rep['moved'][r] = {'side': 'B' if f.IsFlipped() else 'T', 'dist_mm': round(dist, 2)}
for f in fps.values():
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
b.Save(PCB)
json.dump(rep, open('docs/evidence/stage5-dram-decaps.json', 'w'), indent=1)
st = 'passed' if not rep['failed'] else 'FAILED'
print(f"{st}  place  DRAM shift {shift} mm; lifted {len(lift)}, via-aligned {len(rep['aligned'])}, "
      f"moved {len(rep['moved'])}, failed {len(rep['failed'])} {rep['failed']}")
