#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Stage 6 routing support for Vayu Neo (run in the KiCad 9 chroot). Adapted from Vayu Ultra tools/route_pcb.py.

  python3 tools/route_neo.py prep   <out.dsn>        planes, SoC fan-out, power islands, GND stitching, export DSN
  python3 tools/route_neo.py dsn    <out.dsn>        export DSN only (after an import, for the next pass)
  python3 tools/route_neo.py import <in.ses>         import a Freerouting session, refill zones, save
  python3 tools/route_neo.py report                  DRC summary to docs/evidence/stage6-drc.json

Stack-up (docs/04): F.Cu sig | In1 GND | In2 sig | In3 GND | In4 PWR | In5 sig | In6 GND | B.Cu sig.
Vias are through vias with via-in-pad (POFV, docs/04 "HDI"). Fan-out and routing vias are 0.30/0.15 mm,
inside the JLC minimum (0.25/0.15) and the kicad_dru "3 mil in BGA fan-outs" rule. A 0.45 mm via cannot
escape a 0.65 mm BGA.

LPDDR5: U500/U501 use LPDDR5_FBGA-315_12.4x15mm_P0.8x0.7mm (16 December 2026; ball map cross-checked by
tools/check_lp5_ballmap.py). They are fanned out like the SoC. DDR lengths stay ungraded until the Rockchip
routing table fills tools/data/rk3588_lpddr5_rules.json (OI-SRC-02).
"""
import json, os, re, sys
from pathlib import Path
import pcbnew

PCB = 'hardware/kicad/vayu-neo.kicad_pcb'
GND_LAYERS = ['In1.Cu', 'In3.Cu', 'In6.Cu']
POWER_LAYER = 'In4.Cu'
SOC = 'U400'
DRAM = ('U500', 'U501')
VIA_D, VIA_DRILL = 0.30, 0.15
CU = ['F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'In5.Cu', 'In6.Cu', 'B.Cu']


def mm(v):
    return pcbnew.FromMM(float(v))


def add_zone(board, layer, net, pts, priority=0, clearance=0.15, min_w=0.12):
    z = pcbnew.ZONE(board)
    z.SetLayer(board.GetLayerID(layer))
    z.SetNet(net)
    z.SetMinThickness(mm(min_w))
    z.SetLocalClearance(mm(clearance))
    z.SetAssignedPriority(priority)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    poly = z.Outline(); poly.NewOutline()
    for x, y in pts:
        poly.Append(int(x), int(y))
    board.Add(z)
    return z


def new_via(board, pos, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pos)
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL))
    v.SetNet(net)
    return v


class Index:
    """Coarse 1 mm grid over pads, tracks and vias, for collision checks (from Vayu Ultra)."""
    def __init__(self, board, cell=1.0):
        self.c, self.g = mm(cell), {}
        for it in list(board.GetPads()) + list(board.GetTracks()):
            self.add(it)

    def add(self, it):
        bb = it.GetBoundingBox()
        for i in range(bb.GetLeft() // self.c, bb.GetRight() // self.c + 1):
            for j in range(bb.GetTop() // self.c, bb.GetBottom() // self.c + 1):
                self.g.setdefault((i, j), []).append(it)

    def near(self, bb):
        out = {}
        for i in range(bb.GetLeft() // self.c, bb.GetRight() // self.c + 1):
            for j in range(bb.GetTop() // self.c, bb.GetBottom() // self.c + 1):
                for it in self.g.get((i, j), ()):
                    out[id(it)] = it
        return out.values()


LAYER_IDS = None


CLASS_CLR = {'Default': 0.1, 'SE_50': 0.1, 'PWR': 0.1, 'DDR': 0.089, 'USB_90': 0.15, 'PCIE_100': 0.15, 'DIFF_100': 0.15}
HOLE_MIN = 0.2   # JLC hole to hole (kicad_dru)


def class_clr(net):
    return mm(CLASS_CLR.get(net.GetNetClassName(), 0.1))


def clear(idx, item, net, clr):
    bb = item.GetBoundingBox(); bb.Inflate(mm(0.8))
    is_via = item.GetClass() == 'PCB_VIA'
    for other in idx.near(bb):
        if is_via and other.GetClass() == 'PCB_VIA' or (other.GetClass() == 'PAD' and other.HasHole()):
            d = (item.GetPosition() - other.GetPosition()).EuclideanNorm() if is_via else None
            od = other.GetDrillValue() if other.GetClass() == 'PCB_VIA' else max(other.GetDrillSize().x, other.GetDrillSize().y)
            if d is not None and d < mm(VIA_DRILL) / 2 + od / 2 + mm(HOLE_MIN):
                return False
        if other.GetNetCode() == net.GetNetCode():
            continue
        c = max(clr, class_clr(net), class_clr(other.GetNet()))
        for L in LAYER_IDS:
            if other.IsOnLayer(L) and item.IsOnLayer(L) and \
                    item.GetEffectiveShape(L).Collide(other.GetEffectiveShape(L), c):
                return False
        if other.GetClass() == 'PAD' and other.HasHole() and \
                item.GetEffectiveShape(pcbnew.F_Cu).Collide(other.GetEffectiveHoleShape(), mm(0.2)):
            return False
    return True


KEEPOUTS = []


def in_keepout(pos):
    return any(z.Outline().Collide(pcbnew.VECTOR2I(pos), mm(VIA_D / 2 + 0.05)) for z in KEEPOUTS)


def has_via(idx, pad):
    """True if a via of the pad's net already sits inside the pad (e.g. a SoC fan-out via under a via-aligned cap)."""
    bb = pad.GetBoundingBox()
    for other in idx.near(bb):
        if other.GetClass() == 'PCB_VIA' and other.GetNetCode() == pad.GetNetCode() and bb.Contains(other.GetPosition()):
            return True
    return False


def drop_via(board, idx, pad, clr, offsets=True):
    """Through via in the pad if it clears every layer; else a short stub to a clear site nearby."""
    net = pad.GetNet(); c = pad.GetPosition()
    if has_via(idx, pad):
        return True
    outer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
    sites = [(0, 0)]
    if offsets:
        sites += [(r * dx, r * dy) for r in (0.5, 0.75, 1.0)
                  for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]
    for dx, dy in sites:
        pos = pcbnew.VECTOR2I(c.x + mm(dx), c.y + mm(dy))
        if in_keepout(pos):
            continue
        v = new_via(board, pos, net)
        stub = None
        if (dx, dy) != (0, 0):
            stub = pcbnew.PCB_TRACK(board)
            stub.SetStart(c); stub.SetEnd(pos); stub.SetLayer(outer); stub.SetWidth(mm(0.2)); stub.SetNet(net)
        if clear(idx, v, net, clr) and (stub is None or clear(idx, stub, net, clr)):
            board.Add(v); idx.add(v)
            if stub is not None:
                board.Add(stub); idx.add(stub)
            return True
    return False


def grid_of(fp):
    """Ball grid of a BGA footprint: (pad, (col, row)) cells, columns, rows, pitch x, pitch y, origin."""
    pads = list(fp.Pads())
    xs = sorted(set(round(pcbnew.ToMM(p.GetPosition().x), 3) for p in pads))
    ys = sorted(set(round(pcbnew.ToMM(p.GetPosition().y), 3) for p in pads))
    px = min(b - a for a, b in zip(xs, xs[1:]) if b - a > 0.2)
    py = min(b - a for a, b in zip(ys, ys[1:]) if b - a > 0.2)
    x0, y0 = xs[0], ys[0]
    cell = [(p, (round((pcbnew.ToMM(p.GetPosition().x) - x0) / px), round((pcbnew.ToMM(p.GetPosition().y) - y0) / py)))
            for p in pads]
    return cell, round((xs[-1] - x0) / px) + 1, round((ys[-1] - y0) / py) + 1, px, py, x0, y0


def fanout(board, idx, fp, st, key, clr, margin=2):
    """Via in every GND and power ball and in used signal balls of ring 2 and deeper; In4 islands for the rails."""
    cell, nc, nr, px, py, x0, y0 = grid_of(fp)
    netpads = {}
    for f in board.GetFootprints():
        for p in f.Pads():
            netpads[p.GetNetname()] = netpads.get(p.GetNetname(), 0) + 1
    count = {}
    for p, _ in cell:
        count[p.GetNetname()] = count.get(p.GetNetname(), 0) + 1
    power_sites = {}
    for p, (c, r) in cell:
        name = p.GetNetname()
        if not name or name.startswith('unconnected-') or netpads.get(name, 0) < 2:
            st[key + '_unused'] += 1
            continue
        ring = min(c, r, nc - 1 - c, nr - 1 - r)
        is_pwr = name != 'GND' and count[name] >= 3
        if name != 'GND' and not is_pwr and ring < 2:
            st[key + '_surface'] += 1
            continue
        if drop_via(board, idx, p, clr, offsets=False):
            st[key + ('_gnd' if name == 'GND' else '_power' if is_pwr else '_signal')] += 1
            if is_pwr:
                power_sites[(c, r)] = p.GetNet()
        else:
            st[key + '_blocked'] += 1
            if is_pwr:
                power_sites[(c, r)] = p.GetNet()
    if not power_sites:
        return
    sites = list(power_sites.items())
    by_net = {}
    for c in range(-margin, nc + margin):
        for r in range(-margin, nr + margin):
            (pc, pr), net = min(sites, key=lambda s: (s[0][0] - c) ** 2 + (s[0][1] - r) ** 2)
            by_net.setdefault(net.GetNetname(), (net, []))[1].append((c, r))
    hx, hy = px / 2, py / 2
    for name, (net, cells) in by_net.items():
        ps = pcbnew.SHAPE_POLY_SET()
        for c, r in cells:
            cx, cy = x0 + c * px, y0 + r * py
            o = pcbnew.SHAPE_POLY_SET(); o.NewOutline()
            for dx, dy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
                o.Append(mm(cx + dx), mm(cy + dy))
            ps.BooleanAdd(o)
        ps.Simplify()
        ps.Inflate(-mm(0.1), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, mm(0.01))
        for k in range(ps.OutlineCount()):
            ol = ps.Outline(k)
            pts = [(ol.CPoint(j).x, ol.CPoint(j).y) for j in range(ol.PointCount())]
            if len(pts) >= 3:
                add_zone(board, POWER_LAYER, net, pts, priority=1, clearance=0.1)
                st['islands'] += 1


def prep(board):
    global LAYER_IDS
    LAYER_IDS = [board.GetLayerID(n) for n in CU]
    for t in list(board.GetTracks()):
        board.Delete(t)
    for z in list(board.Zones()):
        board.Delete(z)
    bb = board.GetBoardEdgesBoundingBox(); i = mm(0.3)
    outline = [(bb.GetLeft() + i, bb.GetTop() + i), (bb.GetRight() - i, bb.GetTop() + i),
               (bb.GetRight() - i, bb.GetBottom() - i), (bb.GetLeft() + i, bb.GetBottom() - i)]
    gnd = board.FindNet('GND')
    for L in GND_LAYERS:
        add_zone(board, L, gnd, outline, priority=0, clearance=0.15)
    board.SetLayerType(board.GetLayerID(POWER_LAYER), pcbnew.LT_POWER)
    idx = Index(board)
    KEEPOUTS[:] = [z for f in board.GetFootprints() for z in f.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()] + \
                  [z for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    st = {f'{k}_{t}': 0 for k in ('soc', 'dram') for t in ('gnd', 'power', 'signal', 'surface', 'blocked', 'unused')}
    st.update({'islands': 0, 'stitch_gnd': 0, 'stitch_gnd_blocked': 0})
    fanout(board, idx, board.FindFootprintByReference(SOC), st, 'soc', mm(0.089))
    for r in DRAM:
        fanout(board, idx, board.FindFootprintByReference(r), st, 'dram', mm(0.089), margin=0)
    # GND stitching: through via in (or next to) every SMD GND pad off the BGAs
    for f in board.GetFootprints():
        if f.GetReference() in (SOC,) + DRAM:
            continue
        for p in f.Pads():
            if p.GetNetname() != 'GND' or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            if drop_via(board, idx, p, mm(0.1)):
                st['stitch_gnd'] += 1
            else:
                st['stitch_gnd_blocked'] += 1
    fill(board)
    return st


def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def export_dsn(board_path, dsn):
    """Export the DSN, then patch the via padstack."""
    b = pcbnew.LoadBoard(board_path)
    ok = pcbnew.ExportSpecctraDSN(b, dsn)
    if not ok:
        raise SystemExit('FAILED  route  DSN export')
    s = Path(dsn).read_text()
    # every via padstack becomes the 0.30/0.15 mm fan-out via (KiCad reads size:drill back from the name)
    names = set(re.findall(r'\(padstack "(Via\[[^"]*\]_\d+:\d+_um)"', s))
    d = int(VIA_D * 1000); dr = int(VIA_DRILL * 1000)
    for n in names:
        new = re.sub(r'_\d+:\d+_um$', f'_{d}:{dr}_um', n)
        s = s.replace(f'"{n}"', f'"{new}"')
    s = re.sub(r'\(shape \(circle ([^ ]+) 450\)\)', r'(shape (circle \1 %d))' % d, s)
    Path(dsn).write_text(s)
    return len(names)


def report(board_path):
    out = 'docs/evidence/stage6-drc.json'
    os.system(f'kicad-cli pcb drc --schematic-parity --format json -o {out} {board_path} >/dev/null')
    d = json.load(open(out))
    from collections import Counter
    c = Counter((v['severity'], v['type']) for v in d['violations'])
    err = sum(n for (s, _), n in c.items() if s == 'error')
    print(f"{'passed' if err == 0 and not d['unconnected_items'] else 'FAILED'}  drc  errors {err}, "
          f"warnings {sum(c.values()) - err}, unconnected {len(d['unconnected_items'])}, parity {len(d['schematic_parity'])}")
    for (s, t), n in c.most_common(15):
        print(f'info  drc  {s} {t}: {n}')
    return d


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'prep':
        b = pcbnew.LoadBoard(PCB)
        st = prep(b)
        b.Save(PCB)
        import gen_neo; gen_neo.apply_netclasses()
        print('info  route  prep', json.dumps(st))
        json.dump(st, open('docs/evidence/stage6-prep.json', 'w'), indent=1)
        print('info  route  via padstacks patched', export_dsn(PCB, sys.argv[2]))
    elif cmd == 'dsn':
        print('info  route  via padstacks patched', export_dsn(PCB, sys.argv[2]))
    elif cmd == 'import':
        b = pcbnew.LoadBoard(PCB)
        ok = pcbnew.ImportSpecctraSES(b, sys.argv[2])
        fill(b)
        b.Save(PCB)
        import gen_neo; gen_neo.apply_netclasses()
        print(f"{'passed' if ok else 'FAILED'}  route  import {sys.argv[2]}")
    elif cmd == 'report':
        report(PCB)
