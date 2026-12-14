#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Summarise a KiCad DRC JSON report in Qynetic CLI format. Pass = 0 errors, 0 unconnected, 0 parity.
usage: python3 tools/drc_summary.py <drc.json> [--stage-label TEXT]"""
import json
import sys
from collections import Counter

d = json.load(open(sys.argv[1]))
c = Counter((v["severity"], v["type"]) for v in d["violations"])
err = sum(n for (s, _), n in c.items() if s == "error")
warn = sum(n for (s, _), n in c.items() if s == "warning")
unc, par = len(d.get("unconnected_items", [])), len(d.get("schematic_parity", []))
ok = err == 0 and unc == 0 and par == 0
print(f"{'passed' if ok else 'failed'}  drc  kicad {d.get('kicad_version', '?')}, {err} errors, {warn} warnings, "
      f"{unc} unconnected, {par} parity")
for (s, t), n in sorted(c.items()):
    print(f"{s}  drc  {t}: {n}")
sys.exit(0 if ok else 1)
