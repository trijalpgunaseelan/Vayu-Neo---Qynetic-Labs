#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Prove the KiCad 9 ERC run is live: copy the schematic, inject known faults, expect ERC to catch each.

  fault 1: delete the PWR_FLAG on ST_EMMC_VDDI          -> expect power_pin_not_driven
  fault 2: alter the embedded Device:R graphic          -> expect lib_symbol_mismatch (library check live)

Runs kicad-cli 9 inside the chroot at $KICAD9_ROOT (default /opt/questing).
Writes docs/evidence/stage3-erc-selftest.json.
"""
import json
import os
import shutil
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CH = Path(os.environ.get("KICAD9_ROOT", "/opt/questing"))


def drop_first_symbol(text, libid):
    i = text.index(f'(symbol (lib_id "{libid}")')
    depth = 0
    for n in range(i, len(text)):
        depth += {"(": 1, ")": -1}.get(text[n], 0)
        if depth == 0:
            return text[:i] + text[n + 1:]
    raise ValueError("unbalanced")


def fault_flag(d):
    p = d / "sheets/06-storage-boot.kicad_sch"
    p.write_text(drop_first_symbol(p.read_text(), "power:PWR_FLAG"))


def fault_lib(d):
    p = d / "sheets/12-gpio-misc.kicad_sch"
    s = p.read_text()
    j = s.index("(rectangle", s.index('(symbol "Device:R"'))
    p.write_text(s[:j] + "(circle (center 0 0) (radius 0.5) (stroke (width 0) (type default)) (fill (type none))) " + s[j:])


def run(fault):
    d = CH / "tmp/erc-selftest"
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(ROOT / "hardware/kicad", d)
    fault(d)
    subprocess.run(["chroot", str(CH), "bash", "-c", "cd /tmp/erc-selftest && kicad-cli sch erc --format json "
                    "--severity-all -o /tmp/erc-selftest/e.json vayu-neo.kicad_sch"], check=True, capture_output=True)
    rep = json.loads((d / "e.json").read_text())
    return Counter(v["type"] for s in rep["sheets"] for v in s["violations"])


def main():
    cases = [("drop PWR_FLAG on ST_EMMC_VDDI", fault_flag, "power_pin_not_driven"),
             ("alter embedded Device:R symbol", fault_lib, "lib_symbol_mismatch")]
    res = []
    for name, fn, want in cases:
        c = run(fn)
        res.append(dict(fault=name, expect=want, found=dict(c), caught=c.get(want, 0) > 0))
    ok = sum(r["caught"] for r in res)
    out = {"stage": 3, "check": "erc self-test", "kicad": "9.0.3", "cases": res,
           "status": "passed" if ok == len(res) else "failed"}
    (ROOT / "docs/evidence/stage3-erc-selftest.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"{out['status']}  erc-selftest  {ok}/{len(res)} injected faults caught")


if __name__ == "__main__":
    main()
