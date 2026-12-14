#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Every impedance-controlled net lands in a controlled net class.

Applies the netclass patterns of the generated project (hardware/kicad/vayu-neo.kicad_pro, first match
wins, as KiCad) to every net in the netlist. Fails when a net that looks differential (ends in _P/_N, P/N
after a digit, DP/DM, or carries TX/RX) is left in Default or PWR, or when a pattern matches no net.
usage: python3 tools/check_netclasses.py <netlist.net> [--json out.json]
"""
import fnmatch
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_netlist import find, field, parse  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DIFFLIKE = re.compile(r"(_P|_N|\dP|\dN|_DP|_DM|_DPR|_DMR|TXP|TXN|RXP|RXN)$")
SKIP = re.compile(r"^(unconnected-|Net-)|_AC$|REXT|PWREN|SBU|_DC$|CC\d|ISET|VBUS|LED|(CLKREQ|PERST|WAKE|RST|FLT|CS|DISABLE\d|OCS)_N$|VD_TX_(CEC|SCL|SDA)_P$")


def main():
    pro = json.loads((ROOT / "hardware/kicad/vayu-neo.kicad_pro").read_text())
    pats = [(p["pattern"], p["netclass"]) for p in pro["net_settings"]["netclass_patterns"]]
    root = parse(open(sys.argv[1]).read())
    names = [field(n, "name") for n in find(find(root, "nets")[0], "net")]
    used, assign, bad = set(), {}, []
    for full in names:
        bare = full.split("/")[-1]
        cls = "Default"
        for pat, c in pats:
            if fnmatch.fnmatchcase(full, pat) or fnmatch.fnmatchcase(bare, pat):
                cls = c
                used.add(pat)
                break
        assign[full] = cls
        if cls in ("Default", "PWR") and DIFFLIKE.search(bare) and not SKIP.search(bare):
            bad.append(full)
    unused = [p for p, _ in pats if p not in used]
    counts = {}
    for c in assign.values():
        counts[c] = counts.get(c, 0) + 1
    n_err = len(bad) + len(unused)
    rep = {"check": "net classes", "counts": counts, "uncontrolled_diff_like": bad, "unused_patterns": unused,
           "error_count": n_err, "status": "passed" if n_err == 0 else "failed"}
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(rep, indent=2) + "\n")
    print(f"{rep['status']}  netclass  {len(names)} nets: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    if bad:
        print(f"error  netclass  {len(bad)} differential-looking nets not controlled, e.g. {bad[:8]}")
    if unused:
        print(f"error  netclass  patterns matching no net: {unused}")
    sys.exit(0 if n_err == 0 else 1)


if __name__ == "__main__":
    main()
