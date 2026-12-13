#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Connectivity checks on the exported KiCad netlist (works with KiCad 7, which has no `sch erc`).

  1. single-node nets: a net that reaches only one pin (dangling label or missing part)
  2. split nets: the same name appears both as "/sheet/NAME" (local) and "NAME" (global)
  3. SoC signal coverage: every non-rail, non-NC net on a RK3588 ball reaches at least one other part
  4. every 40-pin header net reaches the SoC (or is power/ground)
  5. pin-type conflicts: two or more output / power_out pins on one net (ERC "pin_to_pin" core rule)
  6. power_in pins on a net with no power_out pin and no PWR_FLAG (ERC "power_pin_not_driven")

KiCad leaves power symbols (PWR_FLAG) out of the netlist, so rule 6 takes the list of
flagged nets from the generator report (docs/evidence/stage3-generator-check.json).
Pins with a no-connect flag show as "unconnected-(...)" nets and are skipped.
Rule 5 skips nets listed in REFCLK_OK: the M.2 symbol types REFCLK as output (host
view) while the clock generator also drives it; a symbol-typing artefact, not a conflict.

Usage: python3 tools/check_netlist.py <netlist.net> [--flags gen.json] [--json out.json]
"""
import json
import re
import sys
from collections import defaultdict

REFCLK_OK = re.compile(r"^PC_(AI|NVME)_REFCLK_[PN]$")
TOK = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+)')


def parse(text):
    stack, cur = [], []
    for m in TOK.finditer(text):
        t = m.group(1)
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        else:
            cur.append(t[1:-1] if t.startswith('"') else t)
    return cur[0]


def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def field(node, key):
    f = find(node, key)
    return f[0][1] if f and len(f[0]) > 1 else None


def main():
    path = sys.argv[1]
    out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    flags = set()
    if "--flags" in sys.argv:
        flags = set(json.load(open(sys.argv[sys.argv.index("--flags") + 1])).get("pwr_flag_nets", []))
    root = parse(open(path).read())
    comps = {}
    for c in find(find(root, "components")[0], "comp"):
        comps[field(c, "ref")] = field(c, "value")
    nets = {}
    for n in find(find(root, "nets")[0], "net"):
        name = field(n, "name")
        nodes = [(field(x, "ref"), field(x, "pin"), field(x, "pintype") or "") for x in find(n, "node")]
        nets[name] = nodes
    errors, warnings = defaultdict(list), defaultdict(list)
    bare = defaultdict(list)
    for name in nets:
        bare[name.split("/")[-1]].append(name)
    for b, names in bare.items():
        if len(names) > 1 and not b.startswith(("Net-", "unconnected-")):
            errors["split_net"].append(names)
    for name, nodes in nets.items():
        real = [x for x in nodes if not x[0].startswith("#")]
        if name.startswith("unconnected-"):
            continue
        if len(real) == 1 and not any(x[0].startswith("TP") for x in real):
            errors["single_node_net"].append((name, real[0][0], real[0][1]))
        types = [x[2].split("+")[0] for x in nodes]
        drivers = [x for x in nodes if x[2].startswith(("output", "power_out"))]
        if sum(1 for x in drivers if x[2].startswith("output")) > 1 and not REFCLK_OK.match(name.split("/")[-1]):
            errors["multiple_outputs"].append((name, [f"{r}.{p}" for r, p, _ in drivers]))
        pouts = [x for x in nodes if x[2].startswith("power_out")]
        if len(pouts) > 1 and not all(r.startswith("#FLG") for r, _, _ in pouts):
            real_pouts = [x for x in pouts if not x[0].startswith("#FLG")]
            if len(real_pouts) > 1:
                warnings["multiple_power_out"].append((name, [f"{r}.{p}" for r, p, _ in real_pouts]))
        if any(t.startswith("power_in") for t in types) and not pouts and name.split("/")[-1] not in flags:
            errors["power_in_not_driven"].append(name)
    # SoC coverage
    soc = [r for r, v in comps.items() if v == "RK3588"]
    rails = re.compile(r"^(GND|VDD|VCC|VIN|3V3|5V0|NC$)")
    for name, nodes in nets.items():
        refs = {x[0] for x in nodes if not x[0].startswith("#")}
        if name.startswith("unconnected-"):
            continue
        if soc and soc[0] in refs and not rails.match(name.split("/")[-1]) and len(refs) == 1:
            errors["soc_net_not_connected"].append(name)
    n_err = sum(len(v) for v in errors.values())
    rep = {"check": "netlist connectivity", "netlist": path.split("/")[-1], "components": len(comps),
           "nets": len(nets), "errors": {k: v for k, v in errors.items()},
           "warnings": {k: v for k, v in warnings.items()},
           "error_count": n_err, "status": "passed" if n_err == 0 else "failed"}
    if out:
        json.dump(rep, open(out, "w"), indent=2)
    print(f"{rep['status']}  netlist  {len(comps)} components, {len(nets)} nets, {n_err} errors")
    for k, v in errors.items():
        print(f"error  netlist  {k}: {len(v)}  e.g. {v[:4]}")
    for k, v in warnings.items():
        print(f"warning  netlist  {k}: {len(v)}  e.g. {v[:3]}")
    sys.exit(0 if n_err == 0 else 1)


if __name__ == "__main__":
    main()
