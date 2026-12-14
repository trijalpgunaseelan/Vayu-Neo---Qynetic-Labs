# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Minimal KiCad 7 schematic builder used by tools/gen_kicad.py.

Copied from Vayu Ultra tools/schgen.py (commit dcb784b); Neo changes: project name,
company line and sheet comment.

- Library symbols are copied from the installed KiCad libraries (flattening
  `extends`), so their pin numbers are the library's, not ours.
- Custom symbols are built from datasheet pin tables (see tools/parts.py) and
  also written to hardware/kicad/vayu.kicad_sym.
- Every pin gets a short wire stub and a net label (or a no-connect flag), so
  connectivity is fully defined by the `nets` dict of each part.
"""
import math
import re
import uuid
from pathlib import Path

KICAD_SYM_DIR = Path("/usr/share/kicad/symbols")
KICAD_FP_DIR = Path("/usr/share/kicad/footprints")
GRID = 2.54


def uid():
    return str(uuid.uuid4())


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


# ------------------------------------------------------------ s-expressions
TOKEN = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+)')


def parse(text):
    stack, cur = [], []
    for m in TOKEN.finditer(text):
        t = m.group(1)
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        else:
            cur.append(t)
    return cur


def dump(node, ind=0):
    """Serialise preserving token order (KiCad is order-sensitive, e.g. `hide`)."""
    if not isinstance(node, list):
        return node
    if all(not isinstance(x, list) for x in node):
        return "(" + " ".join(node) + ")"
    pad = "  " * (ind + 1)
    out = "(" + node[0]
    for x in node[1:]:
        out += ("\n" + pad + dump(x, ind + 1)) if isinstance(x, list) else (" " + x)
    return out + ")"


def unq(s):
    return s[1:-1] if s.startswith('"') else s


_LIB_CACHE = {}


def _lib(libname):
    if libname not in _LIB_CACHE:
        tree = parse((KICAD_SYM_DIR / f"{libname}.kicad_sym").read_text())[0]
        _LIB_CACHE[libname] = {unq(n[1]): n for n in tree if isinstance(n, list) and n[0] == "symbol"}
    return _LIB_CACHE[libname]


def _rename_units(node, old, new):
    for x in node:
        if isinstance(x, list) and x[0] == "symbol":
            nm = unq(x[1])
            if nm.startswith(old + "_"):
                x[1] = q(new + nm[len(old):])


def lib_symbol(libid):
    """Return (sexpr_node_for_lib_symbols, pins) for 'Lib:Name'."""
    libname, name = libid.split(":")
    syms = _lib(libname)
    node = [list(x) if isinstance(x, list) else x for x in syms[name]]
    node = parse(dump(syms[name]))[0]  # deep copy
    ext = next((x for x in node if isinstance(x, list) and x[0] == "extends"), None)
    if ext:
        parent = parse(dump(syms[unq(ext[1])]))[0]
        pname = unq(parent[1])
        props = {unq(x[1]): x for x in node if isinstance(x, list) and x[0] == "property"}
        new = [parent[0], q(name)]
        for x in parent[2:]:
            if isinstance(x, list) and x[0] == "property" and unq(x[1]) in props:
                new.append(props[unq(x[1])])
            else:
                new.append(x)
        _rename_units(new, pname, name)
        node = new
    node[1] = q(libid)
    return node, collect_pins(node)


def collect_pins(node):
    pins = []
    for sub in node:
        if isinstance(sub, list) and sub[0] == "symbol":
            m = re.match(r'.*_(\d+)_(\d+)$', unq(sub[1]))
            unit = int(m.group(1)) if m else 0
            for p in sub:
                if isinstance(p, list) and p[0] == "pin":
                    at = next(x for x in p if isinstance(x, list) and x[0] == "at")
                    num = unq(next(x for x in p if isinstance(x, list) and x[0] == "number")[1])
                    nm = unq(next(x for x in p if isinstance(x, list) and x[0] == "name")[1])
                    pins.append(dict(num=num, name=nm, x=float(at[1]), y=float(at[2]),
                                     ang=float(at[3]), unit=unit, etype=p[1]))
    return pins


# ------------------------------------------------------------ custom symbols
def custom_symbol(name, ref, left, right, footprint, datasheet="", body_w=20.32):
    """left/right: lists of (number, name, etype) or None for a gap."""
    rows = max(len(left), len(right))
    top = math.ceil((rows + 1) / 2) * GRID  # top edge on the 2.54 grid; pins below it on whole grid steps
    lines = []
    for side, plist in (("L", left), ("R", right)):
        for i, p in enumerate(plist):
            if p is None:
                continue
            num, nm, et = p
            y = top - (i + 1) * GRID
            if side == "L":
                x, ang = -body_w / 2 - GRID * 2, 0
            else:
                x, ang = body_w / 2 + GRID * 2, 180
            lines.append(f'(pin {et} line (at {x:.2f} {y:.2f} {ang}) (length 5.08) '
                         f'(name {q(nm)} (effects (font (size 1.27 1.27)))) '
                         f'(number {q(num)} (effects (font (size 1.27 1.27)))))')
    ytop = top
    ybot = ytop - (rows + 1) * GRID
    text = (f'(symbol {q(name)} (pin_names (offset 1.016)) (in_bom yes) (on_board yes) '
            f'(property "Reference" {q(ref)} (at 0 {ytop + 2.54:.2f} 0) (effects (font (size 1.27 1.27)))) '
            f'(property "Value" {q(name)} (at 0 {ybot - 2.54:.2f} 0) (effects (font (size 1.27 1.27)))) '
            f'(property "Footprint" {q(footprint)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
            f'(property "Datasheet" {q(datasheet)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
            f'(symbol {q(name + "_0_1")} (rectangle (start {-body_w / 2:.2f} {ytop:.2f}) (end {body_w / 2:.2f} {ybot:.2f}) '
            f'(stroke (width 0.254) (type default)) (fill (type background)))) '
            f'(symbol {q(name + "_1_1")} ' + " ".join(lines) + '))')
    return parse(text)[0]


# ------------------------------------------------------------ sheet builder
class Sheet:
    def __init__(self, fname, title, ports, notes, paper="A2", base=0, global_pred=None):
        self.base = base
        self.global_pred = global_pred or (lambda n: n == "GND")
        self.fname, self.title, self.ports, self.notes, self.paper = fname, title, ports, notes, paper
        self.lib = {}           # libid -> node
        self.items = []
        self.parts = []         # (ref, libid, value, fp, mpn, nets)
        self.uuid = uid()

    def add(self, ref, sym, x, y, nets, value=None, fp=None, mpn="", dnp=False, unit=1):
        """sym: 'Lib:Name' or a (libid, node) custom tuple. nets: {pin_number: net or 'NC'}."""
        if self.base:
            m = re.match(r"([A-Z]+)(\d+)$", ref)
            ref = f"{m.group(1)}{self.base + int(m.group(2))}"
        if isinstance(sym, tuple):
            libid, node = sym
            pins = collect_pins(node)
            node = parse(dump(node))[0]
            node[1] = q(libid)
        else:
            libid = sym
            node, pins = lib_symbol(sym)
        self.lib[libid] = node
        props = {unq(p[1]): unq(p[2]) for p in node if isinstance(p, list) and p[0] == "property"}
        value = value or props.get("Value", libid.split(":")[1])
        fp = fp or props.get("Footprint", "")
        upins = [p for p in pins if p["unit"] in (0, unit)]
        nums = {p["num"] for p in upins}
        missing = set(nets) - nums
        if missing:
            raise ValueError(f"{self.fname} {ref}: pins {sorted(missing)} not on symbol {libid}")
        undefined = nums - set(nets)
        if undefined:
            raise ValueError(f"{self.fname} {ref}: pins {sorted(undefined, key=str)} of {libid} have no net (use 'NC')")
        self.parts.append(dict(ref=ref, libid=libid, value=value, fp=fp, mpn=mpn, nets=nets, dnp=dnp, unit=unit))
        x, y = round(x / GRID) * GRID, round(y / GRID) * GRID
        pin_uuids = "".join(f'    (pin {q(p["num"])} (uuid {uid()}))\n' for p in upins)
        self.items.append(
            f'  (symbol (lib_id {q(libid)}) (at {x:.2f} {y:.2f} 0) (unit {unit})\n'
            f'    (in_bom {"no" if libid.startswith(("Connector:TestPoint", "Mechanical:MountingHole")) else "yes"}) (on_board yes) '
            f'(dnp {"yes" if dnp else "no"}) (uuid {uid()})\n'
            f'    (property "Reference" {q(ref)} (at {x:.2f} {y - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Value" {q(value)} (at {x:.2f} {y + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Footprint" {q(fp)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "MPN" {q(mpn)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))\n'
            + pin_uuids +
            f'    (instances (project "vayu-neo" (path "@@PATH@@" (reference {q(ref)}) (unit {unit}))))\n  )\n')
        for p in upins:
            px, py = x + p["x"], y - p["y"]
            a = math.radians(p["ang"] + 180)
            dx, dy = round(math.cos(a)), -round(math.sin(a))
            net = nets[p["num"]]
            if net == "NC":
                self.items.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid {uid()}))\n')
                continue
            ex, ey = px + dx * GRID, py + dy * GRID
            self.items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {ey:.2f})) (stroke (width 0) (type default)) (uuid {uid()}))\n')
            ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
            just = "left" if ang in (0, 90) else "right"
            kind = "global_label" if self.global_pred(net) else "label"
            shape = " (shape passive)" if kind == "global_label" else ""
            self.items.append(f'  ({kind} {q(net)}{shape} (at {ex:.2f} {ey:.2f} {ang}) (fields_autoplaced)\n'
                              f'    (effects (font (size 1.0 1.0)) (justify {just}))\n    (uuid {uid()}))\n')

    def render(self, rev, date, root_uuid, sheet_uuid):
        out = [f'(kicad_sch (version 20230121) (generator eeschema)\n  (uuid {self.uuid})\n  (paper {q(self.paper)})\n']
        out.append(f'  (title_block (title {q(self.title)}) (date {q(date)}) (rev {q(rev)}) (company "Qynetic Labs Private Limited")\n'
                   f'    (comment 1 "Vayu Neo - captured sheet") (comment 2 "Pin numbers from vendor datasheets / KiCad library"))\n')
        out.append("  (lib_symbols\n" + "".join("    " + dump(n, 2) + "\n" for n in self.lib.values()) + "  )\n")
        y = 20.32
        for p in self.ports:
            shape = "passive"
            out.append(f'  (hierarchical_label {q(p)} (shape {shape}) (at 12.70 {y:.2f} 180) (fields_autoplaced)\n'
                       f'    (effects (font (size 1.27 1.27)) (justify right)) (uuid {uid()}))\n')
            out.append(f'  (wire (pts (xy 12.70 {y:.2f}) (xy 17.78 {y:.2f})) (stroke (width 0) (type default)) (uuid {uid()}))\n')
            kind = "global_label" if p == "GND" else "label"
            shp = " (shape passive)" if kind == "global_label" else ""
            out.append(f'  ({kind} {q(p)}{shp} (at 17.78 {y:.2f} 0) (fields_autoplaced)\n'
                       f'    (effects (font (size 1.0 1.0)) (justify left)) (uuid {uid()}))\n')
            y += 2.54
        note = "\\n".join(self.notes)
        out.append(f'  (text "{note}" (at {getattr(self, 'note_at', (250.0, 330.0))[0]:.2f} {getattr(self, 'note_at', (250.0, 330.0))[1]:.2f} 0) (effects (font (size 1.4 1.4)) (justify left top)) (uuid {uid()}))\n')
        path = f"/{root_uuid}/{sheet_uuid}"
        out += [i.replace("@@PATH@@", path) for i in self.items]
        out.append(")\n")
        return "".join(out)


def _fp_path(fp):
    lib, name = fp.split(":", 1)
    proj = Path(__file__).resolve().parent.parent / "hardware" / "kicad" / f"{lib.lower()}.pretty" / f"{name}.kicad_mod"
    sysp = KICAD_FP_DIR / f"{lib}.pretty" / f"{name}.kicad_mod"
    return sysp if sysp.exists() else (proj if proj.exists() else None)


def check_pads(sheets):
    """Every symbol pin number must exist as a pad in the assigned footprint."""
    bad = []
    cache = {}
    for s in sheets:
        for p in s.parts:
            path = _fp_path(p["fp"]) if p["fp"] and ":" in p["fp"] else None
            if not path:
                continue
            if path not in cache:
                cache[path] = set(re.findall(r'\(pad "?([^"\s]*)"?\s', path.read_text()))
            missing = [n for n in p["nets"] if n not in cache[path]]
            if missing:
                bad.append((s.fname, p["ref"], p["fp"].split(":")[1], missing[:6]))
    return bad


def check_footprints(sheets):
    bad = []
    for s in sheets:
        for p in s.parts:
            fp = p["fp"]
            if not fp or ":" not in fp:
                bad.append((s.fname, p["ref"], fp))
                continue
            lib, name = fp.split(":", 1)
            proj = Path(__file__).resolve().parent.parent / "hardware" / "kicad" / f"{lib.lower()}.pretty"
            if not ((KICAD_FP_DIR / f"{lib}.pretty" / f"{name}.kicad_mod").exists()
                    or (proj / f"{name}.kicad_mod").exists()):
                bad.append((s.fname, p["ref"], fp))
    return bad
