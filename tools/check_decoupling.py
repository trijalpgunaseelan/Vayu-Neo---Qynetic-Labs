#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Decoupling coverage on the exported KiCad netlist.

  1. every SoC supply net (a net on an RK3588 power_in ball, ground excluded) carries the capacitor
     count of the plan in tools/neo_sheets_core.py DECOUPLING (ROCK 5B+ v1.2 SoC pages, S3), on the net itself
  2. every net that feeds a power_in pin of any IC has at least one capacitor to GND

Capacitors are parts whose reference starts with C and whose other pin is on GND.
Usage: python3 tools/check_decoupling.py <netlist.net> [--json out.json]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_netlist import find, field, parse  # noqa: E402
from neo_sheets_core import DECOUPLING  # noqa: E402


def main():
    path = sys.argv[1]
    out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    root = parse(open(path).read())
    vals = {field(c, "ref"): field(c, "value") for c in find(find(root, "components")[0], "comp")}
    soc = next(r for r, v in vals.items() if v == "RK3588")
    pin_net, nets = {}, {}
    for n in find(find(root, "nets")[0], "net"):
        name = field(n, "name").split("/")[-1]
        nodes = [(field(x, "ref"), field(x, "pin"), field(x, "pintype") or "") for x in find(n, "node")]
        nets[name] = nodes
        for r, p, _ in nodes:
            pin_net[(r, p)] = name
    caps = defaultdict(Counter)  # net -> value -> count
    for (r, p), net in pin_net.items():
        if r.startswith("C") and net != "GND":
            other = pin_net.get((r, "2" if p == "1" else "1"))
            if other == "GND":
                caps[net][vals[r].split()[0]] += 1
    errors = defaultdict(list)
    rows = []
    soc_rails = sorted({n for n, nodes in nets.items() if n != "GND"
                        and any(r == soc and t.startswith("power_in") for r, _, t in nodes)})
    for rail in soc_rails:
        plan = Counter()
        for v, k, _ in DECOUPLING.get(rail, []):
            plan[v] += k
        got = caps.get(rail, Counter())
        short = {v: plan[v] - got.get(v, 0) for v in plan if got.get(v, 0) < plan[v]}
        rows.append(dict(rail=rail, plan=dict(plan), found=dict(got), short=short))
        if not got:
            errors["soc_rail_without_caps"].append(rail)
        elif short:
            errors["soc_rail_below_plan"].append((rail, short))
    for n, nodes in nets.items():
        if n == "GND" or n.startswith("unconnected-"):
            continue
        if any(t.startswith("power_in") and r != soc for r, _, t in nodes) and not caps.get(n):
            errors["ic_supply_without_cap"].append((n, sorted({r for r, _, t in nodes if t.startswith("power_in")})))
    n_err = sum(len(v) for v in errors.values())
    rep = {"check": "decoupling coverage", "soc_rails": len(soc_rails), "rails": rows,
           "errors": dict(errors), "error_count": n_err, "status": "passed" if n_err == 0 else "failed"}
    if out:
        json.dump(rep, open(out, "w"), indent=2)
    total = sum(sum(c.values()) for r, c in caps.items() if r in soc_rails)
    print(f"{rep['status']}  decoupling  {len(soc_rails)} SoC rails, {total} SoC caps, {n_err} errors")
    for k, v in errors.items():
        print(f"error  decoupling  {k}: {len(v)}  e.g. {v[:5]}")
    sys.exit(0 if n_err == 0 else 1)


if __name__ == "__main__":
    main()
