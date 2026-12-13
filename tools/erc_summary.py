#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Summarise a KiCad ERC JSON report: counts by severity and type, in Qynetic CLI format."""
import json
import sys
from collections import Counter

d = json.load(open(sys.argv[1]))
c = Counter()
for s in d["sheets"]:
    for v in s["violations"]:
        c[(v["severity"], v["type"])] += 1
err = sum(n for (sev, _), n in c.items() if sev == "error")
warn = sum(n for (sev, _), n in c.items() if sev == "warning")
print(f"{'passed' if err == 0 else 'failed'}  erc  kicad {d.get('kicad_version', '?')}, "
      f"{len(d['sheets'])} sheets, {err} errors, {warn} warnings")
for (sev, t), n in sorted(c.items()):
    print(f"{sev}  erc  {t}: {n}")
sys.exit(0 if err == 0 else 1)
