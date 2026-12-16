#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Cross-check the LPDDR5 ball map (ROCK 5B+ lettering) against Antmicro's MT62F1G32D4DR pin functions.

Antmicro rows A..T,U,V,W,Y,AA map one-to-one by index onto ROCK 5B+ rows A..T,V,W,Y,AA,AB.
DNU (corner support balls) and Antmicro NC are treated as the same class; RFU likewise.
Usage: tools/check_lp5_ballmap.py [--json out.json]
"""
import json, re, sys
from pathlib import Path

D = Path(__file__).resolve().parent / "data"
A = ["A","B","C","D","E","F","G","H","J","K","L","M","N","P","R","T","U","V","W","Y","AA"]
R = ["A","B","C","D","E","F","G","H","J","K","L","M","N","P","R","T","V","W","Y","AA","AB"]

def cls(x):
    x = x.upper().replace("-", "_")
    x = re.sub(r"_\d+$", "", x) if re.match(r"^(VSS|VDD|DNU|NC|RFU)", x) else x
    return "NC" if x in ("DNU", "NC") else x

def main():
    am = json.loads((D / "sources/antmicro-lpddr5-315-pinfunctions.json").read_text())
    mp = json.loads((D / "lpddr5_map.json").read_text())
    rep = {}
    ok = True
    for u, m in mp.items():
        bad = []
        for k, (pin, _) in m.items():
            r, c = re.match(r"([A-Z]+)(\d+)", k).groups()
            ak = A[R.index(r)] + c
            if cls(pin) != cls(am[ak]):
                bad.append([k, ak, pin, am[ak]])
        full = len(m) == 315 and len(am) == 315
        rep[u] = {"balls": len(m), "agree": len(m) - len(bad), "disagree": bad}
        ok &= full and not bad
        print(f"{'passed' if full and not bad else 'FAILED'}  lp5map  {u}: {len(m)} balls, {len(m) - len(bad)} agree with Antmicro, {len(bad)} disagree")
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(
            {"status": "passed" if ok else "failed", "reference": "Antmicro lpddr5-testbed, Micron MT62F1G32D4DR-031",
             "map": "ROCK 5B+ v1.21 p14 (Micron MT62F1G32D4DS-031 WT)", "results": rep}, indent=1) + "\n")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
