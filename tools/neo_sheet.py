# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Sheet helper for the Vayu Neo generator: automatic placement and value bookkeeping.

`NeoSheet` extends schgen.Sheet. Parts are placed in rows from their real pin and
label extents, so no wire stub or label anchor can land on another part's pin.
Every value that has no cited source is written with a trailing " [CONFIRM]" and
collected in `confirms`, which the generator saves to docs/evidence/.
"""
import math
from collections import defaultdict

from schgen import Sheet, collect_pins, lib_symbol, parse, dump

GRID = 2.54
R0201 = "Resistor_SMD:R_0201_0603Metric"
R0402 = "Resistor_SMD:R_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0201 = "Capacitor_SMD:C_0201_0603Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
FB0402 = "Inductor_SMD:L_0402_1005Metric"
FB0603 = "Inductor_SMD:L_0603_1608Metric"
TVS0402 = "Diode_SMD:D_SOD-523"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT323 = "Package_TO_SOT_SMD:SOT-323_SC-70"


# ISO paper sizes (mm). gen_neo.py builds each sheet on the smallest size its content fits.
PAPERS = [("A3", 420.0, 297.0), ("A2", 594.0, 420.0), ("A1", 841.0, 594.0), ("A0", 1189.0, 841.0)]
FORCE_PAPER = None  # set by gen_neo.py while it tries paper sizes


class NeoSheet(Sheet):
    def __init__(self, fname, title, notes, local_prefix, refbase, paper="A0", width=1100.0):
        if FORCE_PAPER:
            paper, pw, ph = next(p for p in PAPERS if p[0] == FORCE_PAPER)
            width, self.height = pw - 30.0, ph
        else:
            self.height = dict((p[0], p[2]) for p in PAPERS).get(paper, 841.0)
        lp = tuple(local_prefix) if isinstance(local_prefix, (list, tuple)) else (local_prefix,)
        super().__init__(fname, title, [], notes, paper=paper,
                         global_pred=lambda n: not n.startswith(lp))
        self.cnt = defaultdict(lambda: refbase)
        self.note_at = (20.0, 14.0)  # sheet notes top left, parts start below them
        self.cx, self.cy, self.rowh = 20.0, 14.0 + 2.5 * len(notes) + 8.0, 0.0
        self.width = width
        self.confirms = []

    # ------------------------------------------------------------ placement
    def _extent(self, sym, nets, unit):
        if isinstance(sym, tuple):
            pins = collect_pins(sym[1])
        else:
            pins = lib_symbol(sym)[1]
        pins = [p for p in pins if p["unit"] in (0, unit)]
        xs, ys = [0.0], [0.0]
        for p in pins:
            px, py = p["x"], -p["y"]
            a = math.radians(p["ang"] + 180)
            dx, dy = round(math.cos(a)), -round(math.sin(a))
            net = nets.get(p["num"], "NC")
            ln = 0 if net == "NC" else len(net) * 0.85 + 6
            ex, ey = px + dx * (GRID + ln), py + dy * (GRID + ln)
            xs += [px, ex]
            ys += [py, ey]
        return min(xs), max(xs), min(ys), max(ys)

    def add(self, ref, sym, x=None, y=None, nets=None, value=None, fp=None, mpn="", dnp=False, unit=1):
        nets = nets or {}
        if x is None:
            x0, x1, y0, y1 = self._extent(sym, nets, unit)
            w, h = (x1 - x0) + 6, (y1 - y0) + 6
            if self.cx + w > self.width:
                self.cx, self.cy, self.rowh = 20.0, self.cy + self.rowh + 8, 0.0
            x, y = self.cx - x0 + 3, self.cy - y0 + 3
            self.cx += w
            self.rowh = max(self.rowh, h)
        if value and "[CONFIRM]" in value:
            self.confirms.append((self.fname, ref, value, mpn))
        if mpn and "CONFIRM" in mpn and not (value and "[CONFIRM]" in value):
            self.confirms.append((self.fname, ref, value or "", mpn))
        super().add(ref, sym, x, y, nets, value=value, fp=fp, mpn=mpn, dnp=dnp, unit=unit)

    def fits(self):
        """Content clear of the bottom border and the title block (about 40 mm)."""
        return self.cy + self.rowh < self.height - 45.0

    def newrow(self, gap=12):
        self.cx, self.cy, self.rowh = 20.0, self.cy + self.rowh + gap, 0.0

    # ------------------------------------------------------------ shorthands
    def nx(self, prefix):
        self.cnt[prefix] += 1
        return f"{prefix}{self.cnt[prefix]}"

    def R(self, a, b, v, fp=R0402, dnp=False, mpn=""):
        r = self.nx("R")
        self.add(r, "Device:R", nets={"1": a, "2": b}, value=v, fp=fp, dnp=dnp, mpn=mpn)
        return r

    def C(self, a, b, v, fp=C0402, dnp=False, mpn=""):
        r = self.nx("C")
        self.add(r, "Device:C", nets={"1": a, "2": b}, value=v, fp=fp, dnp=dnp, mpn=mpn)
        return r

    def caps(self, rail, plan, gnd="GND"):
        for v, n, fp in plan:
            for _ in range(n):
                self.C(rail, gnd, v, fp)

    def L(self, a, b, v, fp, mpn=""):
        r = self.nx("L")
        self.add(r, "Device:L", nets={"1": a, "2": b}, value=v, fp=fp, mpn=mpn)
        return r

    def FB(self, a, b, v="120R@100MHz", fp=FB0603, mpn=""):
        r = self.nx("FB")
        self.add(r, "Device:FerriteBead", nets={"1": a, "2": b}, value=v, fp=fp, mpn=mpn)
        return r

    def TVS(self, net, v="ESD 5 V, <= 0.5 pF", fp=TVS0402, mpn="BTR04G02 class [CONFIRM]", gnd="GND"):
        r = self.nx("D")
        self.add(r, "Device:D_TVS", nets={"1": net, "2": gnd}, value=v, fp=fp, mpn=mpn)
        return r

    def LED(self, anode, cathode, v, fp="LED_SMD:LED_0603_1608Metric"):
        r = self.nx("D")
        self.add(r, "Device:LED", nets={"2": anode, "1": cathode}, value=v, fp=fp)
        return r

    def NFET(self, g, s, d, v="2SK3018", fp=SOT323, mpn=None):
        r = self.nx("Q")
        self.add(r, "Device:Q_NMOS_GSD", nets={"1": g, "2": s, "3": d}, value=v, fp=fp, mpn=mpn or v)
        return r

    def TP(self, net, v=None, fp="TestPoint:TestPoint_Pad_D1.0mm"):
        r = self.nx("TP")
        self.add(r, "Connector:TestPoint", nets={"1": net}, value=v or net, fp=fp)
        return r

    def FLAG(self, net):
        """PWR_FLAG on a rail driven through a passive part (inductor, ferrite, resistor)."""
        r = self.nx("#FLG")
        if not hasattr(self, "flags"):
            self.flags = []
        self.flags.append(net)
        self.add(r, "power:PWR_FLAG", nets={"1": net}, value="PWR_FLAG")
        return r
