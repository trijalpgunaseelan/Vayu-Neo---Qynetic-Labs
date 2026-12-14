#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Grouped BOM from the exported KiCad netlist.

Writes hardware/bom/vayu-neo-bom.csv. Lines group by value + footprint + MPN.
Distributor numbers and prices are left as CONFIRM: LCSC and Mouser were not reachable from the
build machine (OI-SRC-06), and this repo never invents a price.
Usage: python3 tools/bom.py <netlist.net>
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_netlist import find, field, parse  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "hardware/bom/vayu-neo-bom.csv"


def natural(r):
    m = re.match(r"([A-Z#]+)(\d+)", r)
    return (m[1], int(m[2])) if m else (r, 0)


def main():
    root = parse(open(sys.argv[1]).read())
    groups = defaultdict(list)
    dnp, nobom = [], []
    for c in find(find(root, "components")[0], "comp"):
        ref = field(c, "ref")
        props = {field(p, "name"): field(p, "value") for p in find(c, "property")}
        if "exclude_from_bom" in props:      # test points, mounting holes: not purchased parts
            nobom.append(ref)
            continue
        if "dnp" in props:
            dnp.append(ref)
            continue
        key = (field(c, "value"), field(c, "footprint") or "", props.get("MPN", ""))
        groups[key].append(ref)
    rows = []
    for (val, fp, mpn), refs in sorted(groups.items(), key=lambda kv: natural(sorted(kv[1], key=natural)[0])):
        refs.sort(key=natural)
        status = "CONFIRM" if ("CONFIRM" in val or "CONFIRM" in mpn or not mpn) else "selected"
        rows.append({"line": len(rows) + 1, "qty": len(refs), "refs": " ".join(refs), "value": val,
                     "footprint": fp, "mpn": mpn or "generic, CONFIRM (OI-SRC-06)", "alternate": "CONFIRM",
                     "lcsc": "CONFIRM", "mouser": "CONFIRM", "unit_rs_1k": "CONFIRM", "unit_rs_10k": "CONFIRM",
                     "status": status})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    parts = sum(r["qty"] for r in rows)
    sel = sum(1 for r in rows if r["status"] == "selected")
    print(f"info  bom  {len(rows)} lines, {parts} placed parts, {len(dnp)} DNP, {len(nobom)} not in BOM (test points, mounting holes), {sel} lines with a selected MPN")
    print(f"warning  bom  {len(rows) - sel} lines need an MPN or value CONFIRM; prices CONFIRM on every line (OI-SRC-06)")


if __name__ == "__main__":
    main()
