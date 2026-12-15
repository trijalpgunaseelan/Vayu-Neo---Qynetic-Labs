#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Stage 5 placement for Vayu Neo (run inside the KiCad 9 chroot: tools/kicad9_chroot.sh "python3 tools/place_neo.py").

1. Anchors: edge connectors, mounting holes, M.2 sockets and their stand-offs, SoC, LPDDR5, PMIC, at
   fixed positions from docs/07-layout-status.md section 3.
2. Every other part: target = weighted centroid of the placed pads it shares a net with (GND excluded,
   weight 1/pads-on-net), then a grid legaliser picks the nearest courtyard-free spot on either side.
   The rules: parts that stand tall or have through-hole pins never go under an M.2 card, and nothing
   leaves the board outline.

Card stand-off distance: 73.63 mm from the socket locating-hole line to the 2280 stand-off. It was
measured on the Radxa ROCK 5B v1.41 bottom dimension drawing, where the socket's two locating holes
(20.00 mm apart per TE C-2199230) set the scale. The 2230 stand-off is 50.00 mm shorter (card length
difference). Both are [CONFIRM] against the TE drawing and the PCI-SIG M.2 spec (OI-MECH-06).
"""
import json, math, os, sys
import numpy as np
import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else 'hardware/kicad/vayu-neo.kicad_pcb'
EVID = 'docs/evidence/stage5-placement.json'
W, H, G = 100.0, 72.0, 0.1
NX, NY = int(round(W / G)), int(round(H / G))
EDGE_KEEP = 0.25          # courtyard to board edge for non-edge parts
GAP = 0.05                # extra gap between courtyards
STANDOFF_2280 = 73.63     # [CONFIRM] OI-MECH-06
STANDOFF_2230 = STANDOFF_2280 - 50.0
BOTTOM_PENALTY = 1.0      # mm, cost of putting a part on the bottom side
IC_BOTTOM_PENALTY = 4.0

mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(BOARD)
fps = {f.GetReference(): f for f in b.GetFootprints()}
CORNER = [(3.425, 3.55), (96.575, 3.55), (3.425, 52.55), (96.575, 52.55)]


def state(f, side, rot, x=0.0, y=0.0):
    if f.IsFlipped() != (side == 'B'):
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(rot)
    f.SetPosition(pcbnew.VECTOR2I(mm(float(x)), mm(float(y))))


def pads_rel(f):
    p = f.GetPosition()
    return [(tomm(q.GetPosition().x - p.x), tomm(q.GetPosition().y - p.y)) for q in f.Pads()]


def cy(f):
    """Courtyard bbox offsets (x0, y0, x1, y1) relative to the footprint position."""
    f.BuildCourtyardCaches()
    ps = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    p = f.GetPosition()
    if ps.OutlineCount():
        bb = ps.BBox()
        return (tomm(bb.GetLeft() - p.x), tomm(bb.GetTop() - p.y), tomm(bb.GetRight() - p.x), tomm(bb.GetBottom() - p.y))
    xs, ys = [], []
    for q in f.Pads():
        bb = q.GetBoundingBox()
        xs += [tomm(bb.GetLeft() - p.x), tomm(bb.GetRight() - p.x)]
        ys += [tomm(bb.GetTop() - p.y), tomm(bb.GetBottom() - p.y)]
    return (min(xs) - 0.25, min(ys) - 0.25, max(xs) + 0.25, max(ys) + 0.25)


# local pad coordinates (top side, 0 deg) to solve each state's 2x2 transform
LOCAL = {}
for r, f in fps.items():
    state(f, 'T', 0)
    LOCAL[r] = pads_rel(f)


def xform(f):
    L = np.array(LOCAL[f.GetReference()]); Gp = np.array(pads_rel(f))
    M, *_ = np.linalg.lstsq(L, Gp, rcond=None)
    return M.T  # global = M @ local


def orient_for(f, side, face_local, outward):
    """Rotation that points local vector face_local along the outward unit vector on the given side."""
    for rot in (0, 90, 180, 270):
        state(f, side, rot)
        g = xform(f) @ np.array(face_local, float)
        if np.dot(g, outward) > 0.9 * np.linalg.norm(g):
            return rot
    raise SystemExit(f'FAILED  place  no rotation for {f.GetReference()}')


occ = {'T': np.zeros((NY, NX), bool), 'B': np.zeros((NY, NX), bool)}
low = {'T': np.zeros((NY, NX), bool), 'B': np.zeros((NY, NX), bool)}  # under an M.2 card: low parts only
placed, report = {}, {'anchors': {}, 'auto': {}, 'failed': []}


def cells(x0, y0, x1, y1):
    i0, j0 = max(0, int(math.floor(x0 / G))), max(0, int(math.floor(y0 / G)))
    i1, j1 = min(NX, int(math.ceil(x1 / G))), min(NY, int(math.ceil(y1 / G)))
    return slice(j0, j1), slice(i0, i1)


def is_tht(f):
    return any(q.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for q in f.Pads())


def commit(f, side):
    x0, y0, x1, y1 = cy(f); p = f.GetPosition(); px, py = tomm(p.x), tomm(p.y)
    occ[side][cells(px + x0, py + y0, px + x1, py + y1)] = True
    other = 'B' if side == 'T' else 'T'
    for q in f.Pads():
        if q.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            bb = q.GetBoundingBox()
            occ[other][cells(tomm(bb.GetLeft()) - 0.3, tomm(bb.GetTop()) - 0.3, tomm(bb.GetRight()) + 0.3, tomm(bb.GetBottom()) + 0.3)] = True
    placed[f.GetReference()] = side


def anchor(ref, side, rot, x, y):
    f = fps[ref]; state(f, side, rot, x, y); commit(f, side)
    x0, y0, x1, y1 = cy(f)
    report['anchors'][ref] = {'side': side, 'rot': rot, 'x': round(x, 3), 'y': round(y, 3),
                              'courtyard': [round(x + x0, 2), round(y + y0, 2), round(x + x1, 2), round(y + y1, 2)]}


def edge(ref, side, face_local, which, along, overhang=0.0):
    out = {'rear': (0, 1), 'front': (0, -1), 'left': (-1, 0), 'right': (1, 0)}[which]
    f = fps[ref]; rot = orient_for(f, side, face_local, np.array(out, float))
    state(f, side, rot); x0, y0, x1, y1 = cy(f)
    if which == 'rear':  x, y = along - (x0 + x1) / 2, H + overhang - y1
    if which == 'front': x, y = along - (x0 + x1) / 2, -overhang - y0
    if which == 'left':  x, y = -overhang - x0, along - (y0 + y1) / 2
    if which == 'right': x, y = W + overhang - x1, along - (y0 + y1) / 2
    anchor(ref, side, rot, x, y)


def socket(ref, side, card_out, hole_line, centre, standoff_len, hole_ref):
    """M.2 socket: card points along card_out; locating-hole line at hole_line; returns the shadow rect."""
    f = fps[ref]
    nums = [(q.GetNumber(), q) for q in f.Pads()]
    loc = dict(zip([q.GetNumber() + f'#{i}' for i, q in enumerate(f.Pads())], LOCAL[ref]))
    holes = [LOCAL[ref][i] for i, (n, q) in enumerate(nums) if q.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
    odd = [LOCAL[ref][i] for i, (n, q) in enumerate(nums) if n.isdigit() and int(n) % 2 == 1]
    hc = np.mean(holes, axis=0); oc = np.mean(odd, axis=0)
    card_local = (0.0, float(np.sign(hc[1] - oc[1])))
    rot = orient_for(f, side, card_local, np.array(card_out, float))
    state(f, side, rot); M = xform(f)
    hg = M @ hc  # hole line point relative to position
    d = np.array(card_out, float)
    if d[0]:
        x, y = hole_line - hg[0], centre - hg[1]
    else:
        x, y = centre - hg[0], hole_line - hg[1]
    anchor(ref, side, rot, x, y)
    hp = np.array([x, y]) + hg
    so = hp + d * standoff_len
    anchor(hole_ref, side, 0, float(so[0]), float(so[1]))
    end = so + d * 2.0
    lat = np.array([d[1], d[0]]) * 11.0
    pts = [hp + lat, hp - lat, end + lat, end - lat]
    r = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    low[side][cells(*r)] = True
    report['anchors'][ref]['card_shadow'] = [round(v, 2) for v in r]
    report['anchors'][hole_ref]['standoff_mm'] = standoff_len
    return r


# ---------------------------------------------------------------- anchors (docs/07 section 3)
for i, (x, y) in enumerate(CORNER):
    anchor(f'H{i + 1}', 'T', 0, x, y)
# rear edge (y = 72), left to right
edge('J900', 'T', (0, 1), 'rear', 6.0)                    # USB-C data, mating face +y
edge('J1000', 'T', (0, 1), 'rear', 22.6, overhang=1.54)   # HDMI, "PCB Edge" at y 3.5 vs courtyard 5.04
edge('J901', 'T', (0, 1), 'rear', 42.3)                   # USB 3.0 A x2
edge('J902', 'T', (0, 1), 'rear', 61.2)                   # USB 2.0 A x2
edge('J800', 'T', (0, 1), 'rear', 81.0)                   # RJ45
# left edge (x = 0)
edge('J100', 'T', (0, 1), 'left', 12.6)                   # 12 V barrel
edge('J1100', 'T', (0, -1), 'left', 25.0)                 # 3.5 mm audio (snout at -y)
edge('J101', 'T', (0, 1), 'left', 43.2, overhang=1.115)   # USB-C PD, "PCB Edge" at 2.825 vs 3.94
# front edge (y = 0)
edge('J1200', 'T', (1, 0), 'front', 49.0)                 # 40-pin header (row direction away from edge)
edge('J1003', 'T', (0, 1), 'front', 84.8, overhang=1.04)  # DSI FPC
# right edge (x = 100)
edge('J1001', 'T', (0, 1), 'right', 16.8, overhang=1.04)  # CAM0
edge('J1002', 'T', (0, 1), 'right', 36.2, overhang=1.04)  # CAM1
# bottom: microSD at the left edge, between the 2280 stand-offs
edge('J601', 'B', (0, 1), 'left', 28.9)
# M.2 sockets: both 2280 on the bottom, cards pointing to -x; 2230 Key-E on top, card pointing to -y
socket('J700', 'B', (-1, 0), 93.16, 17.80, STANDOFF_2280, 'H5')   # AI, front; may reach the right edge
socket('J701', 'B', (-1, 0), 87.16, 40.50, STANDOFF_2280, 'H6')   # NVMe, rear; clears corner hole H4
socket('J801', 'T', (0, -1), 42.86, 76.50, STANDOFF_2230, 'H11')  # Wi-Fi, socket back at y 49.4; holes clear J701 pads
# SoC, LPDDR5 (placeholder footprint, area reserved), PMIC
anchor('U400', 'T', 0, 42.6, 36.2)
anchor('U500', 'T', 0, 22.8, 28.2)
anchor('U501', 'T', 0, 22.8, 44.6)
anchor('U300', 'T', 0, 60.5, 22.0)

# Brand line (docs brand rules): bottom silk, front strip between the 40-pin header pins and the card A shadow.
BRAND = ('B', 49.0, 6.65, 34.0, 1.2)
occ[BRAND[0]][cells(BRAND[1] - BRAND[3] / 2, BRAND[2] - BRAND[4] / 2, BRAND[1] + BRAND[3] / 2, BRAND[2] + BRAND[4] / 2)] = True

# ---------------------------------------------------------------- automatic placement
ref_net = {}
net_pads = {}
for r, f in fps.items():
    for q in f.Pads():
        n = q.GetNetname()
        if not n or n.upper().startswith('GND') or n.startswith('unconnected'):
            continue
        net_pads.setdefault(n, []).append((r, q))
        ref_net.setdefault(r, set()).add(n)

PASSIVE = ('R', 'C', 'L', 'FB', 'D', 'TP', 'F')
def kind(r):
    p = ''.join(c for c in r if c.isalpha())
    big = ('XAL5030', 'L_1210', 'L_1008', 'D_SMB')   # power-stage parts are placed with the ICs
    return 'passive' if p in PASSIVE and not any(k in fps[r].GetFPIDAsString() for k in big) else 'ic'

# Parts that may not go on the bottom side (it faces the case floor heat sink and the 2280 cards, docs/07
# section 3) or under an M.2 card: tall packages by package class, plus everything a user touches or sees.
# Medium-height packages (up to about 2.7 mm by package class) may go on the bottom, below the 4.2 mm
# socket stand-off plane, but never under a card, whose own underside parts take part of that gap.
TOP_ONLY = ('CP_Elec', 'XAL5030', 'Connector', 'PinHeader', 'JST', 'Button_Switch', 'LED_SMD')
MEDIUM = ('L_1210', 'C_1210', 'D_SMB', 'SOIC-8')
def top_only(f):
    s = f.GetFPIDAsString()
    return is_tht(f) or any(k in s for k in TOP_ONLY)
def tall(f):
    return top_only(f) or any(k in f.GetFPIDAsString() for k in MEDIUM)

def target(r):
    sx = sy = sw = 0.0
    for n in ref_net.get(r, ()):
        pts = [q.GetPosition() for rr, q in net_pads[n] if rr in placed and rr != r]
        if not pts:
            continue
        w = 1.0 / len(net_pads[n])
        sx += w * np.mean([tomm(p.x) for p in pts]); sy += w * np.mean([tomm(p.y) for p in pts]); sw += w
    return (sx / sw, sy / sw) if sw else None

SHEET_HOME = {1: (8, 10), 2: (60, 12), 3: (60, 22), 4: (42, 36), 5: (22, 36), 6: (10, 28), 7: (70, 30),
              8: (75, 45), 9: (30, 50), 10: (22, 52), 11: (12, 20), 12: (50, 8)}

xs_c = (np.arange(NX) + 0.5) * G
ys_c = (np.arange(NY) + 0.5) * G

def best(f, side, rot, tx, ty, forbid_low, reserve=False, extra=None):
    state(f, side, rot); x0, y0, x1, y1 = cy(f)
    wc = int(math.ceil((x1 - x0 + GAP) / G)); hc = int(math.ceil((y1 - y0 + GAP) / G))
    o = occ[side].copy()
    if forbid_low:
        o |= low[side]
    if reserve:
        o |= bga_reserve[side]
    if extra is not None and side in extra:
        o |= extra[side]
    if is_tht(f):
        o |= occ['B' if side == 'T' else 'T']
    e = int(math.ceil(EDGE_KEEP / G))
    o[:e, :] = o[-e:, :] = True; o[:, :e] = o[:, -e:] = True
    I = np.zeros((NY + 1, NX + 1), np.int32); I[1:, 1:] = o.cumsum(0).cumsum(1)
    if hc > NY or wc > NX:
        return None
    S = I[hc:, wc:] - I[:-hc, wc:] - I[hc:, :-wc] + I[:-hc, :-wc]
    free = S == 0
    if not free.any():
        return None
    # rect top-left cell (j, i) -> footprint position
    px = np.arange(free.shape[1]) * G - x0 + GAP / 2
    py = np.arange(free.shape[0]) * G - y0 + GAP / 2
    cx = px + (x0 + x1) / 2; cy_ = py + (y0 + y1) / 2
    d2 = (cy_[:, None] - ty) ** 2 + (cx[None, :] - tx) ** 2
    d2 = np.where(free, d2, np.inf)
    j, i = np.unravel_index(np.argmin(d2), d2.shape)
    return math.sqrt(d2[j, i]), float(px[i]), float(py[j])


# Bottom side under the SoC and the LPDDR5 packages is kept for their decoupling: no other part goes there.
BGA = ('U400', 'U500', 'U501')
bga_reserve = {'T': np.zeros((NY, NX), bool), 'B': np.zeros((NY, NX), bool)}
for r in BGA:
    f = fps[r]; x0, y0, x1, y1 = cy(f); p = f.GetPosition()
    bga_reserve['B'][cells(tomm(p.x) + x0, tomm(p.y) + y0, tomm(p.x) + x1, tomm(p.y) + y1)] = True

def sheet(r):
    """Schematic sheet from the designator: U400/U1100 -> 4/11 (3-4 digits, U1xxx is sheets 10-12),
    U9001/C4001/C10011/L2004 -> 9/4/10/2, Q100 -> 1."""
    d = ''.join(c for c in r if c.isdigit()); n = int(d or 0)
    if len(d) <= 3 or (r.startswith('U') and d.startswith('1')):
        return n // 100
    return n // 1000

# Decoupling: a 2-pad capacitor with one ground pad and one pad on a net an IC (U*) powers.
ic_pads = {}
LOADS = ('J700', 'J701', 'J801')   # M.2 sockets: their 3.3 V bulk caps belong at the socket pins
POWER_L = ('XAL5030', 'L_1210', 'L_1008')   # buck inductors: output caps belong at the inductor
for r, f in fps.items():
    if r.startswith('U') or r in LOADS or (r.startswith('L') and any(k in f.GetFPIDAsString() for k in POWER_L)):
        for q in f.Pads():
            n = q.GetNetname()
            if n and not n.upper().startswith('GND'):
                ic_pads.setdefault(n, {}).setdefault(r, []).append(q)
decap, owner_count = {}, {}
for r, f in sorted(fps.items()):
    if not r.startswith('C') or len([q for q in f.Pads() if q.GetNumber()]) != 2 or r in placed:
        continue
    nets = [q.GetNetname() for q in f.Pads() if q.GetNumber()]
    g = [n for n in nets if n.upper().startswith('GND')]; pw = [n for n in nets if n and not n.upper().startswith('GND')]
    if len(g) == 1 and len(pw) == 1 and pw[0] in ic_pads:
        owners = ic_pads[pw[0]]
        same = [u for u in owners if sheet(u) == sheet(r)]
        pool = same or list(owners)
        bga = [u for u in pool if u in BGA]
        if bga:
            ic = bga[0]
        else:   # shared rail (e.g. buck inputs): spread caps over the ICs on it, fewest first
            ic = min(sorted(pool), key=lambda u: owner_count.get((u, pw[0]), 0))
        owner_count[(ic, pw[0])] = owner_count.get((ic, pw[0]), 0) + 1
        decap[r] = (ic, pw[0])
cycle = {}
def decap_target(r):
    ic, n = decap[r]
    qs = ic_pads[n][ic]
    k = cycle.get((ic, n), 0); cycle[(ic, n)] = k + 1
    # spread caps over the IC's pins on that net; small caps first take the pins in order
    q = qs[(k * 7) % len(qs)] if len(qs) > 1 else qs[0]
    p = q.GetPosition()
    return tomm(p.x), tomm(p.y)

def pkg_size(r):
    s = fps[r].GetFPIDAsString()
    for k, v in (('0201', 0), ('0402', 1), ('0603', 2), ('0805', 3), ('1206', 4), ('1210', 5)):
        if k in s:
            return v
    return 6

IC_PRI = {'U400': 0, 'U500': 1, 'U501': 1, 'U300': 2}
order_ic = sorted([r for r in fps if r not in placed and kind(r) == 'ic' and r not in decap],
                  key=lambda r: (not top_only(fps[r]), -(len(ref_net.get(r, ()))), r))
order_dc = sorted(decap, key=lambda r: (IC_PRI.get(decap[r][0], 3), decap[r][0], pkg_size(r), r))
order_ps = sorted([r for r in fps if r not in placed and r not in decap and kind(r) != 'ic'],
                  key=lambda r: (-(len(ref_net.get(r, ()))), r))
# Interleave: the anchored ICs' decoupling first, then each IC followed at once by its own decoupling.
by_owner = {}
for r in order_dc:
    by_owner.setdefault(decap[r][0], []).append(r)
seq = []
for u in sorted([u for u in by_owner if u in placed], key=lambda u: (IC_PRI.get(u, 3), u)):
    seq += by_owner.pop(u)
for u in order_ic:
    seq.append(u); seq += by_owner.pop(u, [])
for u in sorted(by_owner):
    seq += by_owner[u]
seq += order_ps
assert len(seq) == len(set(seq)) == len(order_ic) + len(order_dc) + len(order_ps)
# SoC ball grid. Through via-in-pad fan-out (docs/04) exits on the bottom at every ball, so bottom parts
# under the ball field must not cover a via of another net. 0201 decoupling caps go exactly between an
# adjacent rail ball and GND ball (each pad on its own net's via); everything else stays off the field.
soc = fps['U400']
balls = [(tomm(q.GetPosition().x), tomm(q.GetPosition().y), q.GetNetname()) for q in soc.Pads()]
bxs = sorted(set(round(x, 3) for x, _, _ in balls)); bys = sorted(set(round(y, 3) for _, y, _ in balls))
pitch = min(b2 - a for a, b2 in zip(bxs, bxs[1:]) if b2 - a > 0.2); bx0, by0 = bxs[0], bys[0]
ball = {(round((x - bx0) / pitch), round((y - by0) / pitch)): (x, y, n) for x, y, n in balls}
pairs, diag = {}, {}
for (c, rr), (x, y, n) in ball.items():
    if not n or n == 'GND':
        continue
    for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        g = ball.get((c + dc, rr + dr))
        if g and g[2] == 'GND':
            pairs.setdefault(n, []).append(((x + g[0]) / 2, (y + g[1]) / 2, 0 if dr == 0 else 90, (g[0], g[1])))
    # 0402 pads sit 0.96 mm apart, the ball diagonal is 0.92 mm: 0402 caps go on diagonal rail/GND pairs at 45 deg
    for dc, dr in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
        g = ball.get((c + dc, rr + dr))
        if g and g[2] == 'GND':
            diag.setdefault(n, []).append(((x + g[0]) / 2, (y + g[1]) / 2, 45 if dc * dr < 0 else 135, (g[0], g[1])))
soc_field = {'B': np.zeros((NY, NX), bool)}
soc_field['B'][cells(bxs[0] - 0.3, bys[0] - 0.3, bxs[-1] + 0.3, bys[-1] + 0.3)] = True
aligned = 0

DBG = os.environ.get('PLACE_DEBUG')
def place_aligned(f, r, t, sites):
    n = decap[r][1]
    if DBG:
        print('dbg', r, n, len(pairs.get(n, [])), f.GetFPIDAsString())
    for x, y, rot, gpos in sorted(sites.get(n, []), key=lambda s: (s[0] - t[0]) ** 2 + (s[1] - t[1]) ** 2):
        for rr in (rot, rot + 180):
            state(f, 'B', rr, x, y)
            gp = [q.GetPosition() for q in f.Pads() if q.GetNetname() == 'GND'][0]
            if abs(tomm(gp.x) - gpos[0]) > 0.15 or abs(tomm(gp.y) - gpos[1]) > 0.15:
                if DBG: print('  gnd pad off', tomm(gp.x), tomm(gp.y), gpos)
                continue
            x0, y0, x1, y1 = cy(f)
            if occ['B'][cells(x + x0, y + y0, x + x1, y + y1)].any():
                if DBG: print('  occupied', x, y)
                break
            commit(f, 'B')
            return rr, x, y
    return None

for r in seq:
    f = fps[r]
    is_dc = r in decap
    if is_dc and decap[r][0] == 'U400' and any(k in f.GetFPIDAsString() for k in ('0201', '0402')):
        t = decap_target(r)
        res = place_aligned(f, r, t, pairs if '0201' in f.GetFPIDAsString() else diag)
        if res:
            aligned += 1
            report['auto'][r] = {'side': 'B', 'rot': res[0], 'x': round(res[1], 3), 'y': round(res[2], 3),
                                 'decap_for': 'U400', 'target': [round(t[0], 2), round(t[1], 2)], 'dist': 0.0,
                                 'via_aligned': True}
            continue
    t = decap_target(r) if is_dc else target(r)
    if t is None:
        t = SHEET_HOME.get(sheet(r), (50, 36))
    reserve = not (is_dc and decap[r][0] in BGA)
    cands = []
    for side in ('T', 'B'):
        pen = 0.0 if side == 'T' else (BOTTOM_PENALTY if kind(r) == 'passive' else IC_BOTTOM_PENALTY)
        if is_dc and decap[r][0] in BGA:
            pen = 0.0 if side == 'B' else 2.0   # BGA decoupling belongs under the ball field
        if top_only(f) and side == 'B':
            continue
        for rot in (0, 90):
            res = best(f, side, rot, t[0], t[1], tall(f), reserve, soc_field)
            if res:
                cands.append((res[0] + pen + (0.01 if rot else 0), side, rot, res[1], res[2]))
    if not cands:
        report['failed'].append(r); continue
    cost, side, rot, x, y = min(cands)
    state(f, side, rot, x, y); commit(f, side)
    report['auto'][r] = {'side': side, 'rot': rot, 'x': round(x, 3), 'y': round(y, 3), 'decap_for': decap.get(r, [None])[0],
                         'target': [round(t[0], 2), round(t[1], 2)], 'dist': round(cost, 2)}

# Silk policy (dense HDI, 0201/0402): designators live on the assembly (Fab) layer and in the assembly PDFs;
# silk keeps part outlines and pin-1 marks only. The brand line goes to the first clear strip found.
for r, f in fps.items():
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
report['silk_designators_hidden'] = len(fps)
report['soc_decaps_via_aligned'] = aligned

for d in b.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetText().startswith('VAYU NEO'):
        d.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); d.SetTextThickness(mm(0.12))
        side, x, y = BRAND[:3]
        d.SetLayer(pcbnew.B_SilkS); d.SetMirrored(True); d.SetTextAngleDegrees(0)
        d.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        bbx = d.GetBoundingBox()
        report['brand_silk'] = {'side': side, 'x': x, 'y': y, 'w_mm': round(tomm(bbx.GetWidth()), 2), 'reserved_w_mm': BRAND[3]}

b.Save(BOARD)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_neo; gen_neo.apply_netclasses()
n_t = sum(1 for s in placed.values() if s == 'T'); n_b = len(placed) - n_t
report['summary'] = {'footprints': len(fps), 'placed': len(placed), 'top': n_t, 'bottom': n_b,
                     'failed': len(report['failed']),
                     'mean_dist_mm': round(float(np.mean([v['dist'] for v in report['auto'].values()])), 2),
                     'standoff_2280_mm': STANDOFF_2280, 'standoff_2230_mm': STANDOFF_2230}
os.makedirs(os.path.dirname(EVID), exist_ok=True)
json.dump(report, open(EVID, 'w'), indent=1)
st = 'passed' if not report['failed'] else 'FAILED'
print(f"{st}  place  {len(placed)}/{len(fps)} placed, top {n_t}, bottom {n_b}, failed {len(report['failed'])} {report['failed'][:20]}")
print(f"info  place  mean distance to target {report['summary']['mean_dist_mm']} mm")
